import os

import pytest
from openai import OpenAI

from app.config import Settings


@pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)
def test_list_available_models():
    settings = Settings()

    with OpenAI(
        api_key=settings.gemini_api_key.get_secret_value(),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        timeout=30.0,
        max_retries=0,
    ) as client:
        models = list(client.models.list())

    model_ids = sorted(model.id for model in models)

    print("\nAvailable models:")
    for model_id in model_ids:
        print(model_id)

    assert model_ids, "The provider returned no models."

@pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)
def test_generate_response():
    from app.llm import generate_response

    response = generate_response("Hola, ¿en qué puedes ayudarme?")

    assert isinstance(response, str)
    assert response.strip()

    print("\nAssistant response:", response)

@pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)
@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "Necesito tres monitores para EMEA",
            {"product": "monitor", "quantity": 3, "region": "EMEA"},
        ),
        (
            "Necesito monitores",
            {"product": "monitor", "quantity": None, "region": None},
        ),
    ],
)
def test_extract_equipment_request(message, expected):
    from app.llm import extract_equipment_request

    result = extract_equipment_request(message)

    assert result.model_dump() == expected