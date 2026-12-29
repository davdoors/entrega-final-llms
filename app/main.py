from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.llm import generate_response, extract_equipment_request
from app.schemas import InterpretationRequest, InterpretationResponse, ConversationMessage

from app.conversations import conversation_store


app = FastAPI(title="Copiloto Pontia", version="0.1.0")

class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class AssistantResponse(BaseModel):
    response: str

@app.get("/health")
def check_health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/assistant", response_model=AssistantResponse)
def ask_assistant(request: AssistantRequest) -> AssistantResponse:
    response = generate_response(request.message)
    return AssistantResponse(response=response)

@app.post("/requests/interpret", response_model=InterpretationResponse)
def interpret_request(
    request: InterpretationRequest,
) -> InterpretationResponse:
    conversation_id = request.conversation_id

    if conversation_id is None:
        conversation_id = conversation_store.create()

    try:
        history = conversation_store.get_history(conversation_id)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        ) from None

    equipment_request = extract_equipment_request(
        message=request.message,
        history=history,
    )

    conversation_store.append(
        conversation_id,
        ConversationMessage(role="user", content=request.message),
    )

    return InterpretationResponse(
        conversation_id=conversation_id,
        request=equipment_request,
    )