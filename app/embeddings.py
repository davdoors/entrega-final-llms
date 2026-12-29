from openai import OpenAI

from app.config import Settings


EMBEDDING_MODEL = "gemini-embedding-2"


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError("Embedding inputs must not be blank.")

    settings = Settings()
    embeddings: list[list[float]] = []

    with OpenAI(
        api_key=settings.gemini_api_key.get_secret_value(),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        timeout=30.0,
        max_retries=2,
    ) as client:
        for text in texts:
            #Crear embeddings para cada texto
            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=text,
            )

            if len(response.data) != 1:
                raise ValueError(
                    "Expected exactly one embedding for each input text."
                )

            embeddings.append(response.data[0].embedding)

    return embeddings