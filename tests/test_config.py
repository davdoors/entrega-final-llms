from app.config import Settings


def test_carga_clave_desde_env(tmp_path, monkeypatch):
    # Evitamos que una variable del sistema sustituya al archivo.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    archivo_env = tmp_path / ".env"
    archivo_env.write_text(
        "GEMINI_API_KEY=clave-ficticia-de-prueba\n",
        encoding="utf-8",
    )

    config = Settings(_env_file=archivo_env)

    assert (
        config.gemini_api_key.get_secret_value()
        == "clave-ficticia-de-prueba"
    )