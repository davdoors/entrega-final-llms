# Entrega Final LLMs

Asistente turístico de Tenerife con RAG sobre `data/TENERIFE.pdf`.
Actualmente permite indexar y consultar la guía desde la terminal; la API solo expone `/health`.

## Instalación

Requiere Python 3.11 o 3.12 y `uv`. Desde la raíz del proyecto:

```bash
uv sync --locked
cp -n .env.example .env
```

Completar `GEMINI_API_KEY` en `.env`. La plantilla incluye modelos y parámetros configurables.
La clave es necesaria para indexar y buscar con Gemini; esas operaciones consumen cuota.
No subir `.env` a Git.

## Índice y búsqueda

```bash
uv run python -m app.index_cli build
uv run python -m app.index_cli load
uv run python -m app.index_cli search "¿Qué puedo visitar en el Teide?"
```

El índice se guarda en `storage/index.sqlite3` (configurable con `INDEX_PATH`), fuera de Git.
`load` lo comprueba sin llamar a Gemini; `search` devuelve fragmentos con fuente y página.
El PDF debe seguir disponible en `DOCUMENT_PATH`.

Si cambia el documento o la configuración, o el índice está dañado, reconstruirlo:

```bash
uv run python -m app.index_cli build --rebuild
```

## API

```bash
uv run uvicorn app.main:app --reload
```

[Swagger](http://127.0.0.1:8000/docs) · [Health](http://127.0.0.1:8000/health).
La API puede arrancar sin clave; la integración RAG y el chat están pendientes.

## Pruebas

```bash
uv run python -m pytest -q
```

Las pruebas locales no llaman al proveedor. Para incluir las de Gemini (consumen cuota):

```bash
RUN_GEMINI_TESTS=1 uv run python -m pytest -q
```
