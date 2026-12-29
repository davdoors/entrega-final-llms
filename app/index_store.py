"""Persistencia SQLite del índice, sin dependencias ni llamadas al proveedor al cargar."""

import hashlib
import json
import sqlite3
from importlib.metadata import version

from app.config import Settings
from app.pdf_documents import PdfChunk, load_pdf_chunks
from app.retrieval import VectorIndex


class IndexStoreError(ValueError):
    """Índice ausente, incompatible o dañado; reconstruir explícitamente."""


def index_metadata(settings: Settings) -> dict:
    if not settings.document_path.is_file():
        raise FileNotFoundError(f"Documento ausente: {settings.document_path}")
    return {
        "format_version": 1,
        "document_sha256": hashlib.sha256(settings.document_path.read_bytes()).hexdigest(),
        "source": settings.document_path.name,
        "embedding_model": settings.embedding_model,
        "embedding_base_url": settings.llm_base_url,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "splitter": "recursive-character-v1",
        "splitter_version": version("langchain-text-splitters"),
        "pypdf_version": version("pypdf"),
    }


def build_index(settings: Settings, *, rebuild: bool = False, embedding_function=None) -> VectorIndex:
    """Construye una vez; solo reemplaza un índice existente con rebuild=True."""
    path = settings.index_path
    if path.exists() and not rebuild:
        raise IndexStoreError("El índice ya existe. Usa load o build --rebuild.")
    metadata = index_metadata(settings)
    chunks = load_pdf_chunks(settings.document_path, chunk_size=settings.chunk_size,
                             chunk_overlap=settings.chunk_overlap)
    if embedding_function is None:
        from app.embeddings import generate_embeddings
        embedding_function = lambda texts: generate_embeddings(texts, settings=settings)
    index = VectorIndex.from_chunks(chunks, embedding_function=embedding_function)
    metadata["dimension"] = len(index._embeddings[0])
    metadata["chunk_count"] = len(chunks)
    path.parent.mkdir(parents=True, exist_ok=True)
    # DDL y datos comparten transacción: un fallo conserva el índice anterior.
    with sqlite3.connect(path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("CREATE TABLE IF NOT EXISTS metadata (value TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS chunks (id TEXT PRIMARY KEY, content TEXT NOT NULL, source TEXT NOT NULL, page INTEGER NOT NULL, embedding TEXT NOT NULL)")
        connection.execute("DELETE FROM metadata")
        connection.execute("DELETE FROM chunks")
        connection.execute("INSERT INTO metadata VALUES (?)", (json.dumps(metadata),))
        for number, (chunk, vector) in enumerate(zip(chunks, index._embeddings), 1):
            connection.execute("INSERT INTO chunks VALUES (?, ?, ?, ?, ?)",
                               (f"chunk-{number:06d}", chunk.content, chunk.source,
                                chunk.page, json.dumps(vector, allow_nan=False)))
    return index


def load_index(settings: Settings, *, embedding_function=None) -> VectorIndex:
    """Valida contra el documento/configuración actuales sin embeber documentos."""
    expected = index_metadata(settings)
    if not settings.index_path.is_file():
        raise IndexStoreError("Índice ausente. Ejecuta python -m app.index_cli build.")
    try:
        with sqlite3.connect(settings.index_path.as_uri() + "?mode=ro", uri=True) as connection:
            records = connection.execute("SELECT value FROM metadata").fetchall()
            if len(records) != 1:
                raise ValueError("Metadatos ausentes o duplicados")
            metadata = json.loads(records[0][0])
            if any(metadata.get(key) != value for key, value in expected.items()):
                raise IndexStoreError("Índice incompatible. Ejecuta build --rebuild.")
            rows = connection.execute("SELECT id, content, source, page, embedding FROM chunks ORDER BY id").fetchall()
        chunks = [PdfChunk(content=row[1], source=row[2], page=row[3]) for row in rows]
        vectors = [json.loads(row[4]) for row in rows]
        if len(rows) != metadata["chunk_count"] or not vectors or len(vectors[0]) != metadata["dimension"]:
            raise ValueError("Conteo o dimensión incorrectos")
        if any(not c.content.strip() or c.source != expected["source"] or c.page < 1 for c in chunks):
            raise ValueError("Fragmento inválido")
        if embedding_function is None:
            from app.embeddings import generate_embeddings
            embedding_function = lambda texts: generate_embeddings(texts, settings=settings)
        return VectorIndex(chunks, vectors, embedding_function=embedding_function)
    except IndexStoreError:
        raise
    except (sqlite3.Error, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        raise IndexStoreError("Índice dañado. Ejecuta build --rebuild.") from exc
