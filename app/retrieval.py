from collections.abc import Callable
from app.timing import stage
from dataclasses import dataclass
from math import isfinite

from app.embeddings import generate_embeddings
from app.pdf_documents import PdfChunk
from app.similarity import cosine_similarity


@dataclass(frozen=True)
class SearchResult:
    chunk: PdfChunk
    score: float


class VectorIndex:
    """Índice de búsqueda semántica, independiente del tema del documento."""
    def __init__(
        self,
        chunks: list[PdfChunk],
        embeddings: list[list[float]],
        *,
        embedding_function: Callable[[list[str]], list[list[float]]] | None = None,
    ) -> None:
        if not chunks or len(chunks) != len(embeddings):
            raise ValueError("Each chunk must have exactly one embedding.")

        dimension = len(embeddings[0])
        if not dimension or any(
            len(vector) != dimension
            or any(not isfinite(value) for value in vector)
            or not any(vector)
            for vector in embeddings
        ):
            raise ValueError("Embeddings must be finite, non-zero and have equal dimensions.")

        self._embed = embedding_function or generate_embeddings
        self._chunks = chunks
        self._embeddings = embeddings

    @classmethod
    def from_chunks(
        cls,
        chunks: list[PdfChunk],
        *,
        embedding_function: Callable[[list[str]], list[list[float]]] | None = None,
    ) -> "VectorIndex":
        embed = embedding_function or generate_embeddings
        embeddings = embed([chunk.content for chunk in chunks])
        return cls(chunks, embeddings, embedding_function=embed)

    def search(self, question: str, top_k: int = 3) -> list[SearchResult]:
        if not question.strip():
            raise ValueError("The question must not be blank.")

        if top_k < 1:
            raise ValueError("top_k must be positive.")
        with stage("embedding"):
            question_embedding = self._embed([question])[0]
        results = [
            SearchResult(
                chunk=chunk,
                score=cosine_similarity(question_embedding, embedding),
            )
            for chunk, embedding in zip(self._chunks, self._embeddings)
        ]

        return sorted(
            results,
            key=lambda result: result.score,
            reverse=True,
        )[:top_k]
