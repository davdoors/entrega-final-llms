# Proyecto de aprendizaje: Pontia Copilot

## Objetivo

Afianzar los conocimientos sobre LLM aprendidos en Pontia desarrollando una
aplicación real: un asistente para solicitudes de material de una empresa.
FastAPI y Swagger proporcionan el soporte para probar la aplicación; el foco
es entender cómo se aplican y se conectan los conceptos de LLM.

El proyecto se encuentra en [Copiloto_Pontia_API](Copiloto_Pontia_API/).
Su [README](Copiloto_Pontia_API/README.md) documenta lo implementado y cómo funciona.
Este documento recoge el plan general y su estado de avance.

## Caso de uso

> Necesito tres monitores para EMEA. ¿Hay stock, qué aprobación necesito y puedes preparar la solicitud?

El objetivo final es interpretar la petición, consultar inventario y normas,
explicar los requisitos con evidencia y preparar un borrador de solicitud.
Preparar una solicitud y aprobarla son acciones diferentes; el backend controla
los permisos y las confirmaciones necesarias.

## Plan de desarrollo y aprendizaje

Construimos la aplicación por versiones para observar qué capacidad añade cada
concepto y qué problema resuelve.

| Etapa | Incorporación al proyecto | Conceptos de Pontia | Comprobación en Swagger |
|---|---|---|---|
| 1. LLM básico | Recibir una petición y responder sin consultar datos externos. | Cliente del proveedor, roles, instrucciones, plantillas y parámetros. | Probar distintas peticiones y observar qué entiende el modelo y qué información le falta. |
| 2. Salida estructurada | Extraer producto, cantidad, región e intención en datos utilizables por la aplicación. | JSON Schema, Pydantic y validación. | Probar peticiones completas, ambiguas y con datos ausentes; distinguir formato válido de contenido correcto. |
| 3. Conversación | Mantener el contexto entre peticiones. | Historial, roles, tokens, ventana de contexto y costes. | Enviar «Necesito monitores» y después «Tres para EMEA»; comparar con y sin historial. |
| 4. Recuperación documental | Buscar las normas de compras de la empresa. | Carga de documentos, chunking, overlap, metadatos, embeddings, similitud y búsqueda vectorial. | Inspeccionar los fragmentos recuperados y experimentar con los parámetros de búsqueda. |
| 5. RAG | Responder sobre las normas utilizando fragmentos recuperados y citando fuentes. | Contexto aumentado, instrucciones de respuesta y evaluación del RAG. | Comparar respuestas sin documentos, con documentos relevantes y con información insuficiente. |
| 6. Herramientas | Consultar inventario, buscar normas y preparar borradores mediante funciones. | Function calling, esquemas, selección de herramientas y bucle de ejecución. | Seguir cada llamada, sus argumentos y sus resultados durante una petición completa. |
| 7. Agente | Pasar del bucle manual a un runner que gestione llamadas sucesivas. | Agente, autonomía, harness, instrucciones y estado. | Comparar los mismos casos con ambas implementaciones. |
| 8. Controles y trazas | Gestionar errores, limitar acciones y exigir confirmación cuando corresponda. | Guardrails, permisos, intervención humana y observabilidad. | Probar stock insuficiente, fallos de herramientas e intentos de saltarse las reglas. |
| 9. Especialistas | Experimentar con especialistas en normas e inventario. | Handoffs y agentes como herramientas. | Comparar la delegación a un especialista con la combinación de resultados por un coordinador. |

## Estado de avance

- **Etapa 1 implementada:** llamada a Gemini mediante el SDK de OpenAI,
  instrucciones de sistema y respuestas desde Swagger. Modelo verificado:
  `gemini-3.1-flash-lite`.
- **Etapa 2 implementada parcialmente:** extracción de producto, cantidad y
  región con Pydantic mediante `POST /requests/interpret`. Se comprobaron en
  Swagger un mensaje completo y otro con cantidad y región ausentes. La intención
  todavía no forma parte del esquema.
- **Etapa 3:** siguiente etapa del plan; el contexto conversacional no se ha
  incorporado en el avance documentado.
- **Etapas 4–9:** planificadas.

Actualmente, quien llama a la API selecciona el endpoint. `/assistant` devuelve
texto y `/requests/interpret` extrae datos; el modelo no decide entre rutas.

## Evaluación durante el desarrollo

La evaluación acompaña todas las etapas mediante pruebas automatizadas y revisión
de resultados en Swagger. Conservamos casos de referencia para comparar versiones.

Distinguimos tres niveles: que la conexión funcione, que la estructura sea válida
y que el contenido responda correctamente a la petición. Las pruebas de integración
con Gemini se activan explícitamente porque realizan llamadas externas y consumen cuota.

Según la etapa, evaluaremos extracción, recuperación de evidencia, selección de
herramientas y respuesta final, junto con tiempo de ejecución y consumo de tokens.
