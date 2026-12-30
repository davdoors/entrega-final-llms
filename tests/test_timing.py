"""Instrumentación y separación de formato sin acceso de red."""
import logging
from types import SimpleNamespace

import pytest
from app import rag
from app.config import Settings
from app.pdf_documents import PdfChunk
from app.retrieval import VectorIndex
from app.schemas import RagAnswer
from app.timing import timed_query, stage


def test_format_only_at_final_generation_and_correlated_timings(monkeypatch, caplog):
    seen = []
    class Client:
        def __init__(self, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
    def tools(client, settings, messages, tool):
        assert 'FINAL_FORMAT_SENTINEL' not in messages[0]['content']
        return []
    def stream(client, options, emit):
        assert 'FINAL_FORMAT_SENTINEL' in options['messages'][0]['content']
        emit('delta', '📍 **Teide**')
        emit('delta', '\n\n- Visita')
        return SimpleNamespace(refusal=None, parsed=RagAnswer(
            answer='📍 **Teide**\n\n- Visita', evidence_sufficient=True, cited_chunk_ids=[1]))
    monkeypatch.setattr(rag, 'OpenAI', Client)
    monkeypatch.setattr(rag, 'request_tools', tools)
    monkeypatch.setattr(rag, 'stream_message', stream)
    monkeypatch.setattr(rag, 'generate_response', lambda *a, **k: 'Teide')
    index = VectorIndex([PdfChunk('Teide', 'guia.pdf', 15)], [[1.0]],
                        embedding_function=lambda texts: [[1.0]])
    with caplog.at_level(logging.INFO, logger='uvicorn.error.timing'):
        result = rag.answer_question('Teide', index, tool=object(),
            final_instructions='FINAL_FORMAT_SENTINEL', emit=lambda *event: seen.append(event),
            settings=Settings(_env_file=None, gemini_api_key='fake'))
    assert result.answer == '📍 **Teide**\n\n- Visita'
    records = [r for r in caplog.records if r.name == 'uvicorn.error.timing']
    messages = [r.getMessage() for r in records]
    for name in ('embedding', 'retrieval', 'tool_decision_and_execution', 'first_text', 'generation', 'total'):
        assert sum(f'stage={name} ' in m for m in messages) == 1
    assert len({m.split('request=')[1].split()[0] for m in messages}) == 1
    assert not any('fake' in m or 'SENTINEL' in m for m in messages)


def test_timing_records_error_and_resets_context(caplog):
    @timed_query
    def fail():
        with stage('simulated_failure'):
            raise ValueError('private text')
    with caplog.at_level(logging.INFO, logger='uvicorn.error.timing'):
        with pytest.raises(ValueError):
            fail()
        with stage('outside_query'):
            pass
    assert 'status=error' in caplog.text
    assert 'private text' not in caplog.text
    assert 'outside_query' not in caplog.text


def test_brief_tool_decision_does_not_leak_into_final_context():
    from unittest.mock import Mock
    from app.tools import request_tools, Tool
    client = Mock()
    client.chat.completions.create.return_value.choices = [
        SimpleNamespace(message=SimpleNamespace(tool_calls=None, content='SIN_HERRAMIENTA'))]
    messages = [{'role': 'system', 'content': 'Reglas originales'},
                {'role': 'user', 'content': 'Pregunta'}]
    tool = Tool('get_weather', 'Tiempo', {}, lambda args: {})
    assert request_tools(client, Settings(_env_file=None), messages, tool) == []
    sent = client.chat.completions.create.call_args.kwargs['messages']
    assert 'SIN_HERRAMIENTA' in sent[0]['content']
    assert messages == [{'role': 'system', 'content': 'Reglas originales'},
                        {'role': 'user', 'content': 'Pregunta'}]
    assert sent[1] == messages[1]
