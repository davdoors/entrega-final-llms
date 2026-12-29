"""Persistencia con el PDF real y vectores simulados; sin consumir cuota."""

import sqlite3
import subprocess
import sys

import pytest

from app.config import Settings
from app.index_store import IndexStoreError, build_index, load_index
from app.retrieval import VectorIndex
from app.pdf_documents import PdfChunk


def config(tmp_path):
    return Settings(_env_file=None, index_path=tmp_path / "index.sqlite3")


def embed(texts):
    return [[1.0, 0.5] for _ in texts]


def test_reload_in_fresh_process_embeds_only_query(tmp_path):
    settings = config(tmp_path)
    build_index(settings, embedding_function=embed)
    code = '''
import sys
from app.config import Settings
from app.index_store import load_index
calls = []
def embed(texts):
    calls.append(texts)
    assert texts == ["Teide"]
    return [[1., .5]]
s = Settings(_env_file=None, index_path=sys.argv[1])
index = load_index(s, embedding_function=embed)
assert calls == []
results = index.search("Teide", top_k=4)
assert calls == [["Teide"]]
assert len(results) == 4
assert all(r.chunk.source == "TENERIFE.pdf" and r.chunk.page > 0 for r in results)
print("Recarga en otro proceso: OK; solo se embebe la consulta")
'''
    result = subprocess.run([sys.executable, "-c", code, str(settings.index_path)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    with sqlite3.connect(settings.index_path) as connection:
        count, distinct_ids = connection.execute("SELECT count(*), count(DISTINCT id) FROM chunks").fetchone()
        assert count == distinct_ids == 30


@pytest.mark.parametrize("change", [{"embedding_model": "other"}, {"chunk_size": 900},
                                     {"chunk_overlap": 100}, {"llm_base_url": "https://example.test/"}])
def test_incompatible_config(tmp_path, change):
    settings = config(tmp_path)
    build_index(settings, embedding_function=embed)
    with pytest.raises(IndexStoreError, match="incompatible"):
        load_index(settings.model_copy(update=change), embedding_function=embed)


def test_document_changed_missing_and_index_missing(tmp_path):
    settings = config(tmp_path)
    with pytest.raises(IndexStoreError, match="ausente"):
        load_index(settings)
    build_index(settings, embedding_function=embed)
    altered = tmp_path / "TENERIFE.pdf"
    altered.write_bytes(settings.document_path.read_bytes() + b"\n")
    with pytest.raises(IndexStoreError, match="incompatible"):
        load_index(settings.model_copy(update={"document_path": altered}))
    altered.unlink()
    with pytest.raises(FileNotFoundError, match="Documento ausente"):
        load_index(settings.model_copy(update={"document_path": altered}))


def test_rebuild_is_explicit_and_provider_failure_preserves_index(tmp_path):
    settings = config(tmp_path)
    build_index(settings, embedding_function=embed)
    before = settings.index_path.read_bytes()
    with pytest.raises(IndexStoreError, match="ya existe"):
        build_index(settings, embedding_function=embed)
    def fail(texts):
        raise RuntimeError("provider unavailable")
    with pytest.raises(RuntimeError):
        build_index(settings, rebuild=True, embedding_function=fail)
    assert settings.index_path.read_bytes() == before
    build_index(settings, rebuild=True, embedding_function=embed)
    assert load_index(settings, embedding_function=embed).search("test")


@pytest.mark.parametrize("damage", ["file", "metadata", "vector", "count"])
def test_corrupt_index(tmp_path, damage):
    settings = config(tmp_path)
    build_index(settings, embedding_function=embed)
    if damage == "file":
        settings.index_path.write_bytes(b"not a database")
    else:
        with sqlite3.connect(settings.index_path) as connection:
            if damage == "metadata":
                connection.execute("UPDATE metadata SET value='{}'")
            elif damage == "vector":
                connection.execute("UPDATE chunks SET embedding='[0, 0]'")
            else:
                connection.execute("DELETE FROM chunks WHERE id='chunk-000001'")
    with pytest.raises(IndexStoreError):
        load_index(settings, embedding_function=embed)


@pytest.mark.parametrize("vectors", [[[0., 0.]], [[float('nan'), 1.]], [[1.], [1., 2.]]])
def test_invalid_vectors(vectors):
    with pytest.raises(ValueError):
        VectorIndex([PdfChunk("a", "a.pdf", 1)] * len(vectors), vectors)
