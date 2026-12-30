"""Contratos de conversación y respuestas respaldadas por documentos."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ConversationMessage(BaseModel, frozen=True):
    """
    Un mensaje anterior y quién lo escribió.
    """
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class RagRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    enhanced_format: bool = True


    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("La pregunta no puede estar vacía.")
        return value.strip()


class RagAnswer(BaseModel):
    answer: str = Field(
        min_length=1,
        description="Answer in Spanish, grounded only in the provided evidence.",
    )
    evidence_sufficient: bool = Field(
        description=(
            "Whether the provided evidence is sufficient to answer "
            "the user's question."
        ),
    )
    cited_chunk_ids: list[int] = Field(
        description="Identifiers of the evidence chunks supporting the answer.",
    )

class RagSource(BaseModel):
    chunk_id: int
    source: str
    page: int


class RagResponse(BaseModel):
    answer: str
    evidence_sufficient: bool
    sources: list[RagSource]
