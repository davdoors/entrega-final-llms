"""Punto de entrada de la API del asistente turístico de Tenerife."""

from fastapi import FastAPI

app = FastAPI(title="Asistente turístico de Tenerife", version="0.1.0")


@app.get("/health")
def check_health() -> dict[str, str]:
    """Comprueba que la API está disponible sin llamar al proveedor."""
    return {"status": "ok"}
