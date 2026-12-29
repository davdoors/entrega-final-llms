from openai import OpenAI

from app.config import Settings



def generate_embeddings(texts: list[str], *, settings: Settings | None = None) -> list[list[float]]:
    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError("Embedding inputs must not be blank.")

    settings = settings or Settings()
    embeddings: list[list[float]] = []

    with OpenAI(
        api_key=settings.require_api_key(),
        base_url=settings.llm_base_url,
        timeout=30.0,
        max_retries=2,
    ) as client:
        for text in texts:
            #Crear embeddings para cada texto
            response = client.embeddings.create(
                model=settings.embedding_model,
                input=text,
            )

            if len(response.data) != 1:
                raise ValueError(
                    "Expected exactly one embedding for each input text."
                )

            embeddings.append(response.data[0].embedding)

    return embeddings