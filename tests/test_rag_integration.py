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
