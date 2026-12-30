from openai import OpenAI

from app.config import Settings


DEFAULT_SYSTEM_PROMPT = "Responde con claridad y reconoce tus limitaciones."


def generate_response(
    message: str,
    *,
    settings: Settings | None = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
) -> str:
    """Genera texto con instrucciones proporcionadas por la aplicación."""
    settings = settings or Settings()

    with OpenAI(
        api_key=settings.require_api_key(),
        base_url=settings.llm_base_url,
        timeout=30.0,
        max_retries=2,
    ) as client:
        completion = client.chat.completions.create(
            model=settings.llm_model,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
        )
    response_text = completion.choices[0].message.content

    if not response_text or not response_text.strip():
        raise ValueError("The model returned an empty response.")

    return response_text.strip()


def stream_message(client, options, emit):
    """El SDK conserva la respuesta completa y valida el esquema al finalizar."""
    from pydantic_core import from_json

    shown = ""
    with client.beta.chat.completions.stream(**options) as stream:
        for event in stream:
            if event.type != "content.delta":
                continue
            try:
                partial = from_json(event.snapshot, allow_partial="trailing-strings")
            except ValueError:
                # Un escape Unicode puede quedar partido entre dos lotes.
                continue
            answer = partial.get("answer") if isinstance(partial, dict) else None
            if isinstance(answer, str) and len(answer) > len(shown):
                if not answer.startswith(shown):
                    raise ValueError("Inconsistent partial answer")
                emit("delta", answer[len(shown):])
                shown = answer
        choice = stream.get_final_completion().choices[0]
        if choice.finish_reason != "stop":
            raise ValueError("Incomplete completion")
        return choice.message
