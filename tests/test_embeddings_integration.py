import math
import os

import pytest

from app.embeddings import generate_embeddings


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)


def test_generate_embeddings():
    texts = [
        "Department head approval is required above 500 EUR.",
        "¿Quién debe aprobar una solicitud de 600 euros?",
    ]

    embeddings = generate_embeddings(texts)

    assert len(embeddings) == len(texts)

    dimension = len(embeddings[0])

    assert dimension > 0
    assert all(len(vector) == dimension for vector in embeddings)
    assert all(
        math.isfinite(value)
        for vector in embeddings
        for value in vector
    )
    assert all(
        any(value != 0 for value in vector)
        for vector in embeddings
    )

    print(f"\nTexts: {len(texts)}")
    print(f"Embedding dimension: {dimension}")
    print(f"First vector preview: {embeddings[0][:5]}")

def test_related_text_has_higher_similarity():
    from app.similarity import cosine_similarity

    question, related, unrelated = generate_embeddings(
        [
            "¿Quién debe aprobar una solicitud de 600 euros?",
            "Department head approval is required above 500 EUR.",
            "Bananas grow in warm tropical climates.",
        ]
    )

    related_score = cosine_similarity(question, related)
    unrelated_score = cosine_similarity(question, unrelated)

    print(f"\nRelated text: {related_score:.4f}")
    print(f"Unrelated text: {unrelated_score:.4f}")

    assert related_score > unrelated_score