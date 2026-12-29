from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID


class EquipmentRequest(BaseModel):
    product: str | None = Field(
        default=None,
        description="Equipment requested by the user, in singular form.",
    )
    quantity: int | None = Field(
        default=None,
        gt=0,
        description="Number of units explicitly requested by the user.",
    )
    region: str | None = Field(
        default=None,
        description="Company region explicitly mentioned by the user.",
    )

class ConversationMessage(BaseModel):
    """
    Un mensaje anterior y quién lo escribió.
    """
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class InterpretationRequest(BaseModel):
    """
    El mensaje actual y su ID de conversación.
    """
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: UUID | None = None

class InterpretationResponse(BaseModel):
    """
    La respuesta a la solicitud de interpretación.
    """
    conversation_id: UUID
    request: EquipmentRequest

class RagRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class RagAnswer(BaseModel):
    answer: str = Field(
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