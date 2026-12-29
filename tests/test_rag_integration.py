"""Comprobación real explícita del endpoint; consume cuota."""
import os

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.config import Settings
from app.main import app


@pytest.mark.skipif(os.getenv("RUN_GEMINI_TESTS") != "1", reason="Requires explicit Gemini access.")
@pytest.mark.parametrize("question,sufficient", [
    ("¿Qué puedo visitar en el Parque Nacional del Teide según la guía?", True),
    ("¿Cuál es la contraseña de mi red wifi doméstica?", False),
])
def test_real_rag(question, sufficient):
    with TestClient(app) as client:
        response = client.post("/rag", json={"question": question})
    assert response.status_code == 200, f"HTTP {response.status_code}: {response.json().get('detail')}"
    body = response.json()
    assert body["answer"].strip()
    assert body["evidence_sufficient"] is sufficient
    if sufficient:
        assert body["sources"]
    reader = PdfReader(Settings().document_path)
    for source in body["sources"]:
        assert source["source"] == Settings().document_path.name
        assert 1 <= source["page"] <= len(reader.pages)
        assert reader.pages[source["page"] - 1].extract_text().strip()
    print({"question": question, **body})


@pytest.mark.skipif(os.getenv("RUN_GEMINI_TESTS") != "1", reason="Requires explicit Gemini access.")
def test_real_conversation():
    with TestClient(app) as client:
        def create():
            uid = client.post("/conversations").json()["conversation_id"]
            return f"/conversations/{uid}/messages"

        def ask(path, question):
            response = client.post(path, json={"question": question})
            assert response.status_code == 200
            body = response.json()
            print(question, body)
            assert body["evidence_sufficient"] and body["sources"]
            return body["answer"].lower()

        first, second = create(), create()
        ask(first, "Prefiero miradores. ¿Qué puedo visitar en el Parque Nacional del Teide?")
        ask(second, "Quiero visitar La Laguna. ¿Qué puedo ver en su casco histórico?")
        assert "mirador" in ask(first, "¿Qué sitios me recomiendas allí según mi preferencia? Indica el tipo de lugar y el nombre del parque.")
        assert "laguna" in ask(first, "Cambio de planes, prefiero La Laguna. ¿Qué puedo ver en su casco histórico? Incluye el nombre de la ciudad.")
        assert "laguna" in ask(second, "¿En qué ciudad están esos lugares?")


@pytest.mark.skipif(os.getenv("RUN_GEMINI_TESTS") != "1", reason="Requires Gemini and Open-Meteo.")
def test_real_weather_conversation(monkeypatch):
    from app import weather

    execute = weather.get_weather
    results = []

    def record(arguments):
        result = execute(arguments)
        results.append(result)
        return result

    monkeypatch.setattr(weather, "get_weather", record)
    with TestClient(app) as client:
        uid = client.post("/conversations").json()["conversation_id"]
        for question, place in [
            ("¿Qué temperaturas y probabilidad de precipitación se prevén hoy en Puerto de la Cruz?", "Puerto de la Cruz"),
            ("¿Y mañana allí?", "Puerto de la Cruz"),
            ("¿Y en La Laguna pasado mañana?", "San Cristóbal de La Laguna"),
            ("¿Qué tiempo hará en Adeje el 2 de marzo de 2030?", None),
            ("¿Qué tiempo hará mañana en el pico del Teide?", "Pico del Teide"),
            ("¿Qué tiempo hará mañana en Candelaria, Tenerife?", None),
        ]:
            results.clear()
            response = client.post(f"/conversations/{uid}/messages", json={"question": question})
            assert response.status_code == 200
            body = response.json()
            print(question, results, body, flush=True)
            assert len(results) == 1
            assert body["answer"].strip() and not body["sources"]
            assert body["evidence_sufficient"] is bool(place)
            if place:
                assert results[0]["location"] == place and results[0]["source"] == "Open-Meteo"
                assert "open-meteo" in body["answer"].lower()
            else:
                assert "error" in results[0]
