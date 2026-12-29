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
