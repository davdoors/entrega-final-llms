import os
from pathlib import Path

import pytest

from app.pdf_documents import load_pdf_chunks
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
    chunks = load_pdf_chunks(
        file_path=PDF_PATH,
        chunk_size=1000,
        chunk_overlap=150,
    )
    return PolicyIndex.from_chunks(chunks)


def test_retrieve_approval_policy(policy_index):
    results = policy_index.search(
        "¿Quién debe aprobar una solicitud de exactamente 3000 euros?",
        top_k=3,
    )

    assert len(results) == 3
    assert any(
        result.chunk.page == 2
        and "Department head" in result.chunk.content
        for result in results
    )

    for position, result in enumerate(results, start=1):
        print(
            f"\n--- Result {position} | "
            f"Page {result.chunk.page} | "
            f"Score {result.score:.4f} ---"
        )
        print(result.chunk.content)

@pytest.mark.parametrize(
    ("question", "expected_evidence"),
    [
        (
            "¿Qué aprobaciones necesita un monitor especializado de "
            "450 EUR enviado de España a Francia dentro de EMEA?",
            [
                (2, "Team manager"),
                (3, "IT compatibility review"),
                (3, "logistics review"),
            ],
        ),
        (
            "Necesito diez monitores para APAC, pero solo hay siete "
            "disponibles. ¿Qué revisiones y restricciones se aplican?",
            [
                (3, "regional operations review"),
                (4, "do not submit the original request"),
                (4, "Partial fulfilment requires explicit acceptance"),
            ],
        ),
    ],
)
def test_retrieve_policy_exceptions(
    policy_index,
    question,
    expected_evidence,
):
    # Known limitation: the specialist case misses the original page-3 IT rule.
    # Keep this assertion active; see README section 7 for investigation notes.
    results = policy_index.search(question, top_k=5)

    for position, result in enumerate(results, start=1):
        print(
            f"\n--- Result {position} | "
            f"Page {result.chunk.page} | "
            f"Score {result.score:.4f} ---"
        )
        print(result.chunk.content)

    for page, phrase in expected_evidence:
        assert any(
            result.chunk.page == page
            and phrase.casefold()
            in " ".join(result.chunk.content.split()).casefold()
            for result in results
        ), f"Missing evidence on page {page}: {phrase}"


def test_retrieve_specialist_equipment_rule(policy_index):
    """Record the known top-3 retrieval miss for the original IT policy rule.

    This diagnostic remains an active assertion. The stage was closed with
    this limitation accepted, not resolved. See README section 7.
    """
    results = policy_index.search(
        "¿Qué revisión de compatibilidad necesitan los monitores especializados?",
        top_k=3,
    )

    for position, result in enumerate(results, start=1):
        print(
            f"\n--- Specialist result {position} | "
            f"Page {result.chunk.page} | "
            f"Score {result.score:.4f} ---"
        )
        print(result.chunk.content)

    assert any(
        result.chunk.page == 3
        and "IT compatibility review".casefold()
        in " ".join(result.chunk.content.split()).casefold()
        for result in results
    )


def test_inspect_results_for_warranty_question(policy_index):
    results = policy_index.search(
        "¿Cuántos años de garantía tienen los monitores?",
        top_k=3,
    )

    assert len(results) == 3

    for position, result in enumerate(results, start=1):
        print(
            f"\n--- Warranty result {position} | "
            f"Page {result.chunk.page} | "
            f"Score {result.score:.4f} ---"
        )
        print(result.chunk.content)
