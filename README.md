# Entrega Final LLMs

Asistente turístico de Tenerife con RAG sobre `data/TENERIFE.pdf`.
Permite indexar la guía, buscar fragmentos y obtener respuestas con fuentes mediante la API.

## Instalación

Requiere Python 3.11 o 3.12 y `uv`. Desde la raíz del proyecto:

```bash
uv sync --locked
cp -n .env.example .env
```

Completar `GEMINI_API_KEY` en `.env`. La plantilla incluye modelos y parámetros configurables.
Indexar, buscar y generar respuestas requieren la clave de Gemini y consumen cuota.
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

Usa `build` solo la primera vez. Si el índice se daña o cambian el PDF, la fragmentación,
el modelo de embeddings o `LLM_BASE_URL`, reconstruye el índice:

```bash
uv run python -m app.index_cli build --rebuild
```

## Chat y API

```bash
uv run uvicorn app.main:app --reload
```

[Abrir el chat](http://127.0.0.1:8000/) · [Swagger](http://127.0.0.1:8000/docs) · [Health](http://127.0.0.1:8000/health).
El chat crea la conversación al preguntar. Pulsa Intro para enviar o Mayús+Intro para
cambiar de línea. Detener descarta el borrador. Una vez validada la respuesta,
Ver todo muestra el texto pendiente. Reiniciar borra el historial.
Abre las páginas citadas desde la respuesta. Al recargar empiezas otra conversación.
Desmarca **Formato mejorado** para recibir texto sencillo (en la API, `"enhanced_format": false`).

`POST /conversations/UUID/messages/stream` acepta la misma pregunta y devuelve
eventos JSON por línea (`status`, `delta`, `done` o `error`). Solo `done` confirma la respuesta.

```bash
curl -X POST http://127.0.0.1:8000/rag \
  -H 'Content-Type: application/json' \
  -d '{"question":"¿Qué puedo visitar en el Teide?"}'
```

`POST /rag` recibe `question` (1–4000 caracteres, no vacía) y devuelve `answer`,
`evidence_sufficient` y `sources` con `chunk_id`, `source` y `page` (desde 1).
Los identificadores corresponden a los fragmentos de esa respuesta. Si falta evidencia,
lo indica en la respuesta. Cada petición es independiente y utiliza `TOP_K` fragmentos.

Errores: `422` entrada inválida; `503` configuración, documento/índice no disponible,
conexión o cuota; `502` rechazo o respuesta inválida del proveedor; `504` tiempo agotado.

### Conversaciones

Crea una conversación y sustituye `UUID` por el `conversation_id` devuelto. Repite el
segundo comando con cada pregunta. El último borra el historial y conserva el ID.

```bash
curl -X POST http://127.0.0.1:8000/conversations
curl -X POST http://127.0.0.1:8000/conversations/UUID/messages \
  -H 'Content-Type: application/json' -d '{"question":"Prefiero miradores. ¿Qué puedo ver en el Teide?"}'
curl -X DELETE http://127.0.0.1:8000/conversations/UUID/messages
```

Las conversaciones mantienen el contrato de `/rag` y añaden una llamada a Gemini
para decidir si consultar el tiempo. Los seguimientos añaden otra para reformular la pregunta.

Prueba «¿Qué tiempo hará mañana en La Laguna?» y después «¿Y en Adeje?».
[Open-Meteo](https://open-meteo.com/) no requiere otra clave para uso no comercial.
La aplicación admite hasta tres combinaciones de lugar y día por turno, desde hoy
hasta dentro de 15 días (hora canaria). Para una semana, elige hasta tres días por mensaje.
El [catálogo local](data/locations.json) incluye 119 lugares. Prueba «¿Qué tiempo hará
en la playa de Benijo mañana?». Para el Teide, distingue entre cumbre, parque y teleférico.
Si editas el catálogo, reinicia la aplicación. Las páginas de `sources` corresponden a la guía.

Usa un solo proceso. Al reiniciarlo se pierden los historiales y sus IDs
(`404` si no existen, `422` si el formato es inválido).

El historial usa hasta tres turnos y el 70 % de `HISTORY_MAX_TOKENS` (por defecto, 2.000).
La primera vez, `tiktoken` necesita conexión para descargar el vocabulario. Para dejarlo en caché:

```bash
uv run python -c "import tiktoken; tiktoken.get_encoding('o200k_base')"
```

## Pruebas

```bash
uv run python -m pytest -q
```

Para probar el formato y el buffer del chat con Node.js:

```bash
node --test tests/*.test.mjs
```

Las pruebas locales no llaman al proveedor. Para incluir las de Gemini y Open-Meteo,
configura la clave y crea antes el índice. Estas pruebas consumen cuota:

```bash
RUN_GEMINI_TESTS=1 uv run python -m pytest -q
```
