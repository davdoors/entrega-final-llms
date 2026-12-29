from dataclasses import dataclass

from app.embeddings import generate_embeddings
from app.pdf_documents import PdfChunk
from app.similarity import cosine_similarity


@dataclass(frozen=True)
class SearchResult:
    chunk: PdfChunk
    score: float


class PolicyIndex:
    def __init__(
        self,
        chunks: list[PdfChunk],
        embeddings: list[list[float]],
    ) -> None:
        if not chunks or len(chunks) != len(embeddings):
            raise ValueError("Each chunk must have exactly one embedding.")

        self._chunks = chunks
        self._embeddings = embeddings

    @classmethod
    def from_chunks(cls, chunks: list[PdfChunk]) -> "PolicyIndex":
        embeddings = generate_embeddings(
            [chunk.content for chunk in chunks]
        )
        return cls(chunks, embeddings)

    def search(self, question: str, top_k: int = 3) -> list[SearchResult]:
        if not question.strip():
            raise ValueError("The question must not be blank.")

        if top_k < 1:
            raise ValueError("top_k must be positive.")
        #Crear embedding de la pregunta
        question_embedding = generate_embeddings([question])[0]
        #Buscar los chunks más similares
        results = [
            SearchResult(
                chunk=chunk,
                score=cosine_similarity(question_embedding, embedding),
            )
            for chunk, embedding in zip(self._chunks, self._embeddings) #zip para combinar los chunks y los embeddings
        ]

        return sorted(
            results,
            key=lambda result: result.score,
            reverse=True,
        )[:top_k]