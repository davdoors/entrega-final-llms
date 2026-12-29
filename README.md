# Entrega Final LLMs

Proyecto en desarrollo para construir un asistente turístico de Tenerife con RAG sobre una guía PDF, conversación multiturno y consulta meteorológica.

## Estado actual

La aplicación dispone de una API FastAPI, conexión configurable con Gemini, procesamiento de PDF por páginas, generación de embeddings y módulos de recuperación y respuesta con fuentes. La guía está disponible en `data/TENERIFE.pdf`.

La comprobación de disponibilidad está disponible en `GET /health`. El RAG turístico aún no está integrado en la API. También están pendientes el índice vectorial persistente, el chat turístico, la consulta meteorológica y el streaming.

## Requisitos

- Python 3.11 o 3.12.
- `uv` para instalar dependencias y ejecutar el proyecto.
- Una clave de Gemini con acceso a los modelos configurados, para las operaciones que llaman al proveedor.

## Instalación y configuración

Ejecutar los comandos desde la carpeta `entrega-final-llms`.

```bash
uv sync --locked
```

Si todavía no existe `.env`, crearlo a partir de la plantilla:

```bash
cp -n .env.example .env
```

Editar `.env` y completar `GEMINI_API_KEY`. La plantilla también incluye los modelos, los parámetros de generación y la configuración de fragmentación y recuperación. Los valores predeterminados están definidos en `app/config.py`.

No subir `.env` al repositorio ni compartir la clave. La disponibilidad de los modelos configurados todavía no se ha verificado mediante llamadas al proveedor.

## Ejecución

```bash
uv run uvicorn app.main:app --reload
```

- Documentación interactiva de la API: [Swagger](http://127.0.0.1:8000/docs).
- Comprobación de disponibilidad: [Health](http://127.0.0.1:8000/health), que devuelve `{"status":"ok"}`.

La API puede arrancar sin clave. Actualmente solo se expone `/health`; los endpoints del caso de estudio anterior se han retirado. Las funciones internas que llaman a Gemini necesitan una clave válida y acceso al proveedor y pueden consumir cuota.

## Pruebas

Comprobar la configuración y el procesamiento de la guía de Tenerife sin llamadas al proveedor:

```bash
uv run python -m pytest -q
```

Las pruebas de integración con Gemini están desactivadas por defecto. Se habilitan con `RUN_GEMINI_TESTS=1` y consumen cuota. La evaluación del asistente turístico completo está pendiente de su integración.

## Estructura

- `app/`: API, configuración, conversación y módulos de LLM y recuperación.
- `app/prompts.py`: instrucciones específicas del asistente turístico.
- `DOCUMENT_PATH`: ruta configurable del documento; por defecto, `data/TENERIFE.pdf`.
- `data/TENERIFE.pdf`: guía turística de la entrega.
- `tests/test_config.py`: pruebas de configuración.
- `tests/test_tenerife_documents.py`: pruebas de procesamiento de la guía.
- `.env.example`: plantilla de configuración sin credenciales.

Las decisiones técnicas, las comparaciones de alternativas y los resultados de evaluación se recogerán en el informe final.
