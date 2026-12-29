import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_GEMINI_TESTS") != "1",
    reason="Requires an explicit connection to Gemini.",
)


def test_user_correction_preserves_previous_details():
    with TestClient(app) as client:
        first_response = client.post(
            "/requests/interpret",
            json={"message": "Necesito tres monitores para EMEA"},
        )

        assert first_response.status_code == 200
        first_result = first_response.json()

        assert first_result["request"] == {
            "product": "monitor",
            "quantity": 3,
            "region": "EMEA",
        }

        second_response = client.post(
            "/requests/interpret",
            json={
                "conversation_id": first_result["conversation_id"],
                "message": "Mejor cinco",
            },
        )

        assert second_response.status_code == 200
        second_result = second_response.json()

        assert (
            second_result["conversation_id"]
            == first_result["conversation_id"]
        )
        assert second_result["request"] == {
            "product": "monitor",
            "quantity": 5,
            "region": "EMEA",
        }


def test_new_conversation_does_not_inherit_previous_details():
    with TestClient(app) as client:
        previous_response = client.post(
            "/requests/interpret",
            json={"message": "Necesito tres monitores para EMEA"},
        )

        assert previous_response.status_code == 200

        new_response = client.post(
            "/requests/interpret",
            json={"message": "Mejor cinco"},
        )

        assert new_response.status_code == 200
        new_result = new_response.json()

        assert (
            new_result["conversation_id"]
            != previous_response.json()["conversation_id"]
        )
        assert new_result["request"] == {
            "product": None,
            "quantity": 5,
            "region": None,
        }