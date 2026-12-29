"""El índice acepta documentos y embeddings ajenos al caso turístico."""

import pytest

from app.pdf_documents import PdfChunk
from app.retrieval import VectorIndex


@pytest.mark.parametrize("source", ["manual.pdf", "guia.pdf"])
def test_index_uses_same_embedding_function_for_documents_and_query(source):
    calls = []

    def embed(texts):
        calls.append(texts)
        vectors = {
            "Primer documento": [1.0, 0.0],
            "Segundo documento": [0.0, 1.0],
            "Consulta": [0.0, 1.0],
        }
        return [vectors[text] for text in texts]

    chunks = [
        PdfChunk("Primer documento", source, 1),
        PdfChunk("Segundo documento", source, 2),
    ]
    index = VectorIndex.from_chunks(chunks, embedding_function=embed)
    results = index.search("Consulta", top_k=1)

    assert calls == [["Primer documento", "Segundo documento"], ["Consulta"]]
    assert results[0].chunk == chunks[1]
    assert results[0].score == pytest.approx(1.0)
