# Entrega Final LLMs

Asistente turístico de Tenerife basado en una guía PDF, con RAG, conversación multiturno y consulta meteorológica.

## Estado inicial

Copia independiente del proyecto de clase `Copiloto_Pontia_API`. El código todavía conserva el caso de solicitudes de equipos; se adaptará por fases. No se han copiado credenciales, entorno virtual, historial Git ni el notebook de pruebas, que podría contener salidas sensibles.

La documentación original se conserva en `docs/README_proyecto_original.md` como referencia histórica; sus resultados no validan este proyecto.

## Preparación

1. Instalar las dependencias con `uv sync`.
2. Crear `.env` a partir de `.env.example` y configurar `GEMINI_API_KEY`.
3. Arrancar con `uv run uvicorn app.main:app --reload`.
4. Abrir Swagger en http://127.0.0.1:8000/docs.

Estas instrucciones se verificarán durante la adaptación. Las pruebas de integración consumen cuota y requieren activación explícita.
