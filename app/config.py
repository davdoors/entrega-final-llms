"""Configuración del proyecto; importar el módulo no realiza llamadas externas."""

from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Parámetros modificables mediante variables de entorno o .env."""

    gemini_api_key: SecretStr = SecretStr("")
    llm_model: str = "gemini-3.1-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    temperature: float = Field(default=0.2, ge=0, le=2)
    top_p: float = Field(default=1.0, gt=0, le=1)
    max_tokens: int = Field(default=1500, gt=0)
    history_max_tokens: int = Field(default=2000, gt=0)
    document_path: Path = PROJECT_ROOT / "data" / "TENERIFE.pdf"
    index_path: Path = PROJECT_ROOT / "storage" / "index.sqlite3"
    chunk_size: int = Field(default=1000, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)
    top_k: int = Field(default=4, gt=0)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> "Settings":
        """El solapamiento debe ser menor que el fragmento."""
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP debe ser menor que CHUNK_SIZE.")
        if not self.document_path.is_absolute():
            self.document_path = PROJECT_ROOT / self.document_path
        if not self.index_path.is_absolute():
            self.index_path = PROJECT_ROOT / self.index_path
        return self

    def require_api_key(self) -> str:
        """Valida la clave solo cuando se necesita acceder al proveedor."""
        key = self.gemini_api_key.get_secret_value().strip()
        if not key:
            raise ValueError("Configura GEMINI_API_KEY en .env antes de llamar al modelo.")
        return key
