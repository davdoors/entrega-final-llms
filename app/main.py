"""Punto de entrada de la API del asistente turístico de Tenerife."""

from uuid import UUID

from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from app.streaming import events
from app.config import PROJECT_ROOT

from fastapi import Depends, FastAPI, HTTPException
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAIError

from app.config import Settings
from app.conversations import Conversation, conversation_store
from app.index_store import IndexStoreError, load_index
from app.prompts import TOURISM_SYSTEM_PROMPT, WEATHER_PROMPT, RESPONSE_FORMAT_PROMPT, WEATHER_FORMAT_PROMPT, PLAIN_RESPONSE_PROMPT
from app.timing import timed_query, stage
from app.weather import weather_tool
from app.rag import answer_question
from app.retrieval import VectorIndex
from app.token_counter import TokenizerUnavailable
from app.schemas import ConversationMessage, RagRequest, RagResponse

app = FastAPI(title="Asistente turístico de Tenerife", version="0.1.0")


def get_settings() -> Settings:
    try:
        settings = Settings()
        settings.require_api_key()
        return settings
    except ValueError:
        raise HTTPException(503, "Configuración inválida. Revisa los parámetros y GEMINI_API_KEY.") from None


def get_index(settings: Settings = Depends(get_settings)) -> VectorIndex:
    # Carga local: nunca construye ni reconstruye embeddings documentales.
    try:
        return load_index(settings)
    except (IndexStoreError, FileNotFoundError):
        raise HTTPException(503, "Documento o índice no disponible o incompatible. Revisa DOCUMENT_PATH y ejecuta python -m app.index_cli build (o build --rebuild).") from None


@app.get("/health")
def check_health() -> dict[str, str]:
    """Comprueba que la API está disponible sin llamar al proveedor."""
    return {"status": "ok"}


@app.post("/rag", response_model=RagResponse)
def ask_document(
    request: RagRequest,
    settings: Settings = Depends(get_settings),
    index: VectorIndex = Depends(get_index),
) -> RagResponse:
    """Responde una pregunta independiente usando el índice persistente y sus citas."""
    return respond(request, settings, index, [])


def respond(
    request: RagRequest, settings: Settings, index: VectorIndex,
    history: list[ConversationMessage], *, conversational: bool = False, emit=None,
) -> RagResponse:
    try:
        return answer_question(
            request.question, index, top_k=settings.top_k, history=history,
            assistant_instructions=TOURISM_SYSTEM_PROMPT + (WEATHER_PROMPT if conversational else ""),
            final_instructions=(RESPONSE_FORMAT_PROMPT + (WEATHER_FORMAT_PROMPT if conversational else "")
                                if request.enhanced_format else PLAIN_RESPONSE_PROMPT),
            tool=weather_tool() if conversational else None, settings=settings, emit=emit,
        )
    except APITimeoutError:
        raise HTTPException(504, "El proveedor ha tardado demasiado. Inténtalo de nuevo.") from None
    except APIConnectionError:
        raise HTTPException(503, "No se puede conectar con el proveedor. Inténtalo de nuevo.") from None
    except APIStatusError as exc:
        if exc.status_code == 429:
            raise HTTPException(503, "Cuota o límite del proveedor alcanzado. Inténtalo más tarde.") from None
        raise HTTPException(502, "El proveedor rechazó la petición. Revisa acceso y modelos configurados.") from None
    except (ValueError, OpenAIError):
        raise HTTPException(502, "Respuesta del proveedor inválida: no se pudo validar el contenido o sus citas.") from None


def get_conversation(conversation_id: UUID) -> Conversation:
    try:
        return conversation_store.get(conversation_id)
    except KeyError:
        raise HTTPException(404, "Conversación no encontrada.") from None


@app.post("/conversations", status_code=201)
def create_conversation() -> dict[str, UUID]:
    return {"conversation_id": conversation_store.create()}


@app.delete("/conversations/{conversation_id}/messages", status_code=204)
def reset_conversation(conversation: Conversation = Depends(get_conversation)) -> None:
    conversation.reset()


@app.post("/conversations/{conversation_id}/messages")
def ask_conversation(
    request: RagRequest,
    conversation: Conversation = Depends(get_conversation),
    settings: Settings = Depends(get_settings),
    index: VectorIndex = Depends(get_index),
) -> RagResponse:
    """Guarda el turno completo solo después de validar la respuesta."""
    return run_turn(request, conversation, settings, index)


@timed_query
def run_turn(request, conversation, settings, index, emit=None):
    with conversation.lock:
        if emit:
            emit("status", "Preparando la consulta…")
        try:
            with stage("history"):
                history = conversation.context(settings.history_max_tokens)
        except TokenizerUnavailable:
            raise HTTPException(503, "No se pudo cargar el vocabulario de tiktoken.") from None
        response = respond(request, settings, index, history, conversational=True, emit=emit)
        if emit:
            emit("status", "Finalizando…")
        conversation.add_turn(request.question, response.answer)
        return response


STATIC = PROJECT_ROOT / "app" / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def chat():
    return FileResponse(STATIC / "index.html")


@app.get("/guide")
def guide(settings: Settings = Depends(get_settings)):
    if not settings.document_path.is_file():
        raise HTTPException(404, "Guía no disponible.")
    return FileResponse(settings.document_path, media_type="application/pdf")


@app.post("/conversations/{conversation_id}/messages/stream")
async def stream_conversation(
    request: RagRequest,
    conversation: Conversation = Depends(get_conversation),
    settings: Settings = Depends(get_settings),
    index: VectorIndex = Depends(get_index),
):
    return StreamingResponse(
        events(lambda emit: run_turn(request, conversation, settings, index, emit)),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
