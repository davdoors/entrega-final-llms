from openai import OpenAI

from app.config import Settings
from app.schemas import EquipmentRequest, ConversationMessage


SYSTEM_PROMPT = """
You are an internal assistant for company equipment requests.
Always respond in Spanish, clearly and briefly.

Use only information provided in the conversation.
You currently have no access to inventory, pricing, or internal policies.

Briefly acknowledge the product, quantity, and region when provided.
Explain which requested facts you cannot verify.

Do not invent company requirements, approval processes, departments,
communication channels, or mandatory request fields.
Ask for clarification only when information is needed to understand
the user's request.

Never claim to have created, approved, or submitted a request.
"""


def generate_response(message: str) -> str:
    #conectar con el modelo
    settings = Settings()

    with OpenAI(
        api_key=settings.require_api_key(),
        base_url=settings.llm_base_url,
        timeout=30.0,
        max_retries=2,
    ) as client:
        #Llamada al modelo
        completion = client.chat.completions.create(
            model=settings.llm_model,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_tokens,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
        )
    #Extraer la respuesta del modelo
    response_text = completion.choices[0].message.content

    if not response_text or not response_text.strip():
        raise ValueError("The model returned an empty response.")

    return response_text.strip()


EXTRACTION_PROMPT = """
Extract the current equipment request from the conversation.

Identify the product, quantity, and company region.
Use the singular form for the product and preserve its original language.

Use previous user messages to understand follow-up messages.
When the user explicitly corrects a value, use the most recent value.
Assistant messages provide conversational context, but their suggestions
are not confirmed facts unless the user confirms them.

Use null for information that is missing or ambiguous.
Never assume a quantity or infer a region from the user's language.
Do not answer the request or invent additional information.
"""


def extract_equipment_request(
    message: str,
    history: list[ConversationMessage] | None = None,
) -> EquipmentRequest:
    """
    Extrae la solicitud de equipos del mensaje y su historial.
    """
    settings = Settings()

    messages = [
        {"role": "system", "content": EXTRACTION_PROMPT},
        *[item.model_dump() for item in (history or [])], # Convierte el historial (de tipo ConversationMessage) a un formato que el modelo pueda entender -> diccionario
        {"role": "user", "content": message},
    ]

    with OpenAI(
        api_key=settings.require_api_key(),
        base_url=settings.llm_base_url,
        timeout=30.0,
        max_retries=2,
    ) as client:
        completion = client.beta.chat.completions.parse(
            model=settings.llm_model,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_tokens,
            messages= messages,
            response_format=EquipmentRequest,
        )

    result = completion.choices[0].message

    if result.refusal:
        raise ValueError("The model refused to process the request.")

    if result.parsed is None:
        raise ValueError("The model returned no structured request.")

    return result.parsed