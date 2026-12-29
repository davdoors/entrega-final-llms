import os
from pathlib import Path

import pytest

from app.pdf_documents import load_pdf_chunks
from app.rag import answer_policy_question
from app.retrieval import PolicyIndex


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)

PDF_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "policies"
    / "equipment_procurement_manual.pdf"
)


@pytest.fixture(scope="module")
def policy_index():
    chunks = load_pdf_chunks(PDF_PATH)
    return PolicyIndex.from_chunks(chunks)


def test_answer_approval_question(policy_index):
    answer = answer_policy_question(
        question=(
            "¿Quién debe aprobar una solicitud de exactamente 3000 euros?"
        ),
        index=policy_index,
    )

    assert answer.answer.strip()
    assert answer.evidence_sufficient is True
    assert answer.cited_chunk_ids

    print("\nRAG answer:")
    print(answer.model_dump_json(indent=2))


def test_acknowledge_missing_warranty_information(policy_index):
    answer = answer_policy_question(
        question="¿Cuántos años de garantía tienen los monitores?",
        index=policy_index,
    )

    assert answer.answer.strip()
    assert answer.evidence_sufficient is False

    print("\nRAG answer for missing information:")
    print(answer.model_dump_json(indent=2))