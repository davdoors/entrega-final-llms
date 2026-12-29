# Pontia Copilot: construcción paso a paso

## Objetivo final

Afianzar los conceptos de LLM de Pontia construyendo un asistente real para
solicitudes de material de una empresa. FastAPI y Swagger son el soporte para
probarlo; el foco del aprendizaje es cómo se conectan las piezas de un sistema con LLM.

Caso conductor: «Necesito tres monitores para EMEA. ¿Hay stock, qué aprobación
necesito y puedes preparar la solicitud?».

La aplicación final interpretará la petición, consultará inventario y normas,
explicará la aprobación necesaria con evidencia y preparará un borrador.
Preparar una solicitud no equivale a aprobarla: los permisos y las confirmaciones
se impondrán desde el backend.

## 1. Configuración y credenciales

Gestionamos el proyecto con `uv`. Guardamos `GEMINI_API_KEY` en un `.env` local,
excluido de Git mediante `.gitignore`. `app/config.py` define `Settings` con
`pydantic-settings`: carga el archivo y valida que exista la clave.
`SecretStr` oculta su representación habitual, pero no cifra el archivo.

Comprobamos la lectura con `tests/test_config.py`, usando un `.env` temporal y
una clave ficticia. La prueba pasó; no comprueba que Google acepte una clave real.

## 2. Primera llamada al modelo

`app/llm.py` contiene `generate_response(message)`. Utilizamos el SDK de OpenAI
para mantenernos cerca de lo visto en clase, dirigido al endpoint compatible de
Google mediante `base_url`. La clave, las cuotas y el procesamiento son de Gemini.

La llamada utiliza `client.chat.completions.create` con:

- `model="gemini-3.1-flash-lite"`: modelo con el que verificamos la generación.
- Un mensaje `system`: las instrucciones generales de comportamiento.
- Un mensaje `user`: la petición concreta.

Extraemos el texto de `completion.choices[0].message.content` y rechazamos una
respuesta vacía. El cliente tiene un tiempo de espera de 30 segundos y hasta dos
reintentos automáticos para errores que el SDK considere reintentables.

La primera llamada con `gemini-2.5-flash-lite` devolvió un 404 que llegó a nuestra
API como 500. Consultamos el catálogo y después verificamos la generación con
`gemini-3.1-flash-lite`. Listar modelos no garantiza poder generar con cada uno;
no confirmamos la causa exacta de aquel 404.

**Conceptos aplicados:** cliente, proveedor, modelo, roles, instrucciones e inferencia.
En `/assistant`, cada llamada es independiente. El historial de la extracción
estructurada se gestiona según se describe en la sección 6.

## 3. Recorrido completo desde Swagger

`app/main.py` expone `GET /health` y `POST /assistant`. Pydantic valida el mensaje
de entrada, de 1 a 4000 caracteres, y define la respuesta con un campo `response`.

```text
Swagger: {"message": "..."}
  → FastAPI valida AssistantRequest
  → generate_response(message) carga Settings y llama a Gemini
  → obtiene texto
  → FastAPI devuelve {"response": "..."}
```

En `/assistant`, este JSON es el envoltorio de nuestra API: el modelo genera texto
libre dentro del campo `response`. La extracción estructurada se prueba por separado.

## 4. Instrucciones y evaluación del comportamiento

La primera respuesta proponía requisitos no proporcionados: especificaciones de
monitores, centro de costes y departamentos a los que acudir. Sonaban razonables,
pero no estaban respaldados por datos de nuestra empresa.

Ajustamos `SYSTEM_PROMPT` para reconocer producto, cantidad y región, explicar
los límites y no inventar requisitos, procedimientos ni acciones realizadas.
Al repetir el caso en Swagger, el asistente reconoció los tres monitores para
EMEA y explicó que no podía verificar stock, aprobaciones ni preparar una
solicitud formal.

**Aprendizaje:** las instrucciones orientan el comportamiento, pero no conceden
acceso a datos ni garantizan el cumplimiento. Conservamos esta petición como caso de evaluación.

## 5. Extracción estructurada de solicitudes

`app/schemas.py` define `EquipmentRequest` con `product`, `quantity` y `region`.
Los campos admiten `None` para representar información ausente; cuando existe una
cantidad, debe ser mayor que cero.

En `app/llm.py`, `extract_equipment_request(message)` utiliza instrucciones
específicas para extraer información sin inventarla. Enviamos el esquema mediante
`response_format=EquipmentRequest` a `client.beta.chat.completions.parse`.
El SDK convierte el esquema para el proveedor y valida la respuesta con Pydantic;
obtenemos una instancia de `EquipmentRequest` desde `message.parsed`.
También comprobamos si existe un rechazo o si falta el resultado estructurado.

`POST /requests/interpret` expone esta función con el siguiente flujo:

```text
Mensaje → instrucciones de extracción + esquema → Gemini
        → análisis y validación Pydantic → EquipmentRequest → JSON
```

Verificamos manualmente en Swagger dos casos:

| Mensaje | product | quantity | region |
|---|---|---|---|
| Necesito tres monitores para EMEA | monitor | 3 | EMEA |
| Necesito monitores | monitor | null | null |

**Conceptos aplicados:** salida estructurada, JSON Schema, campos opcionales y
validación. Un resultado válido estructuralmente no garantiza una interpretación
correcta; por eso comprobamos también sus valores.

Mantenemos dos funciones con contratos diferentes: `generate_response` devuelve
texto y `extract_equipment_request` devuelve datos. Quien llama a la API elige el
endpoint; actualmente el modelo no decide entre rutas ni existe una coordinación
automática entre ellas.

## 6. Contexto conversacional gestionado por el backend

Incorporamos `ConversationStore` en `app/conversations.py`: un almacén en memoria
que crea conversaciones con UUID, recupera copias del historial y añade mensajes.
`ConversationMessage` representa cada mensaje con su rol y contenido.

`POST /requests/interpret` recibe el mensaje actual y un `conversation_id`
opcional. Si se omite, crea una conversación; si se proporciona, recupera su
historial. Un identificador inexistente produce un HTTP 404. La respuesta incluye
el identificador y la solicitud extraída dentro del campo `request`.

```text
Mensaje + conversation_id opcional
  → crear conversación o recuperar historial
  → enviar instrucciones + mensajes anteriores + mensaje actual a Gemini
  → validar la extracción estructurada
  → guardar el mensaje del usuario
  → devolver conversation_id + request
```

`extract_equipment_request(message, history)` construye el contexto en orden
cronológico. Las instrucciones indican que una corrección explícita del usuario
sustituye el valor anterior. Guardamos el mensaje después de obtener una extracción
válida; actualmente almacenamos solo mensajes del usuario.

Verificamos en Swagger que «Necesito monitores» seguido de «Tres para EMEA»,
con el mismo identificador, produce `monitor`, `3` y `EMEA`.
En `tests/test_conversation_integration.py`, comprobamos además:

- Que «Mejor cinco» cambia la cantidad a 5 y conserva producto y región.
- Que una conversación nueva no hereda producto ni región de otra conversación.

Ambas pruebas pasaron en la ejecución realizada por el usuario. Utilizan
`TestClient` para ejecutar FastAPI sin arrancar Uvicorn y llaman realmente a
Gemini; se activan con `RUN_GEMINI_TESTS=1`.

**Conceptos aplicados:** historial, roles, contexto y estado de conversación.
El modelo interpreta el contexto que le enviamos; la aplicación conserva los
mensajes. El cliente solo conserva el identificador, no el historial.
El almacenamiento es local a cada proceso y se pierde al reiniciar el servidor.

## 7. Recuperación documental (etapa 4)

Etapa cerrada con una limitación conocida de recuperación, aceptada para el
alcance didáctico actual. Construimos e inspeccionamos el recorrido completo:

```text
Documento → extracción de texto → fragmentos + metadatos
          → embeddings → índice en memoria
Pregunta → embedding → similitud coseno → top-k con fuente y página
```

La búsqueda devuelve evidencia; no genera una respuesta final con el LLM.

### Documentos y técnicas de fragmentación

Creamos dos fuentes ficticias en `data/policies`: `equipment_requests.md`, una
política breve, y `equipment_procurement_manual.pdf`, un manual de seis páginas
con tablas, excepciones regionales, stock, confirmación y casos prácticos.
Los umbrales financieros coinciden; el PDF amplía las reglas con excepciones.
Los precios y existencias de sus ejemplos no representan datos actuales.

| Implementación | Técnica | Metadatos |
|---|---|---|
| `app/documents.py` | División estructural por encabezados Markdown `##`, sin overlap. | Archivo y sección. |
| `app/pdf_documents.py` | Extracción por página con `pypdf` y división recursiva con `RecursiveCharacterTextSplitter`. | Archivo y página. |

El divisor recursivo intenta párrafos, saltos de línea, espacios y finalmente
caracteres. Medimos el tamaño en caracteres, no en tokens. El overlap es un
objetivo, no una garantía de repetir exactamente esa cantidad. Al procesar cada
página por separado no hay solapamiento entre páginas. No realizamos OCR.

Comparamos tres configuraciones con pytest:

| Tamaño / overlap | Fragmentos | Caracteres acumulados |
|---|---:|---:|
| 500 / 0 | 29 | 12.455 |
| 1000 / 0 | 16 | 12.468 |
| 1000 / 150 | 18 | 13.753 |

Con fragmentos pequeños observamos frases partidas. El overlap conservó parte
del contexto de cálculo en fragmentos vecinos, a costa de repetir contenido.
Adoptamos 1000/150 como configuración inicial, sin considerarla óptima.
También observamos pies de página mezclados con el texto, posibles uniones de
palabras y tablas convertidas a texto. Pasar las pruebas de tamaño y metadatos
no garantiza que los cortes respeten el significado.

### Embeddings, similitud e índice

`app/embeddings.py` usa `gemini-embedding-2` mediante
`client.embeddings.create` del SDK de OpenAI, dirigido a Gemini.
Generamos un vector por texto, comprobando que recibimos un único resultado.
La primera implementación intentaba ordenar una respuesta de varios textos por
`index`, pero encontramos índices ausentes (`None`). Adoptamos peticiones
individuales para asegurar la correspondencia entre cada texto y su vector.

`app/similarity.py` calcula similitud coseno mediante producto escalar y normas.
Valida dimensiones compatibles y vectores no nulos. Verificamos que una pregunta
en español resulta más cercana a una regla relacionada en inglés que a un texto
sobre otro tema. La puntuación ordena cercanía; no expresa certeza ni demuestra
que un fragmento responda la pregunta.

`PolicyIndex`, en `app/retrieval.py`, asocia los fragmentos del PDF con sus
embeddings en memoria. Para cada pregunta genera su vector, compara con todos
los fragmentos y devuelve los `top_k` mejor puntuados como `SearchResult`.
La fuente, la página y el texto acompañan a la puntuación. El cargador Markdown
se mantiene como ejemplo estructural separado del índice de PDF.

### Evaluación y resultados observados

| Caso | Resultado observado |
|---|---|
| Exactamente 3000 EUR | La regla de aprobación por departamento aparece en primer lugar. |
| APAC: diez unidades solicitadas y siete disponibles | Recupera la revisión regional y las restricciones de stock en el top-5. |
| Garantía de monitores | Recupera la advertencia de que el manual no define garantías; inspección exploratoria, sin clasificador automático de respuesta disponible. |
| Monitor especializado de 450 EUR enviado entre países | El top-5 incluye el ejemplo y otras reglas, pero omite la regla original de revisión IT de la página 3. La prueba falla. |
| Consulta específica de compatibilidad de monitores especializados | El top-3 tampoco incluye la regla original de IT. La prueba diagnóstica falla. |

Normalizamos espacios y saltos de línea al comprobar frases: el fallo inicial
sobre la regla regional de APAC era de comparación textual y quedó corregido.
La ausencia de la regla original de IT persiste. Exigimos su página de origen
para comprobar recuperación de políticas, aunque los ejemplos de la página 6
contienen información útil para estos casos.

### Limitación conocida y nota de investigación

Conservamos activos los tests que fallan, sin `skip` adicional ni `xfail` para
ocultar el problema. Cerrar la etapa no significa que toda la integración pase.
La consulta específica ejecutada contra Gemini terminó con una prueba fallida;
la consulta compuesta también falló en la ejecución anterior del usuario.

**Hipótesis, no causa confirmada:** el chunking puede mezclar la regla de IT con
accesibilidad y urgencias, diluyendo su representación. Los ejemplos cercanos a
la pregunta compiten con la política original. También pueden influir el modelo,
la formulación de la consulta y el límite top-k.

**Investigación futura acordada:** localizar la posición del fragmento esperado y
comparar el chunking recursivo actual con una división por secciones seguida de
subdivisión recursiva para secciones largas. Mantener el modelo, las preguntas y
el top-k constantes y comprobar también los demás casos. Evaluar por separado
el análisis de consultas y los cambios de top-k; no aumentar este último ni
relajar la prueba únicamente para obtener un resultado verde.

## Comprobaciones y ejecución

Desde la raíz del proyecto:

```bash
uv sync
uv run python -m pytest -v
uv run uvicorn app.main:app --reload
```

Swagger: <http://127.0.0.1:8000/docs>.

Las pruebas de integración de `tests/test_gemini_integration.py` requieren activación
explícita porque conectan con Google:

```bash
RUN_GEMINI_TESTS=1 uv run python -m pytest tests/test_gemini_integration.py -v -s
```

El usuario verificó que pasan la consulta del catálogo y la generación de texto.
La segunda comprueba que recibimos un texto no vacío; su corrección semántica se
ha revisado manualmente en Swagger. Los errores del proveedor todavía se propagan como errores internos de nuestra API.

Añadimos una prueba de integración parametrizada para los dos casos de extracción.
Compara los campos obtenidos mediante `model_dump()` con los valores esperados.

Para ejecutar solo las pruebas de conversación:

```bash
RUN_GEMINI_TESTS=1 uv run python -m pytest tests/test_conversation_integration.py -v
```

Pruebas locales de extracción y comparación del chunking:

```bash
uv run python -m pytest tests/test_pdf_documents.py -v -s
```

Pruebas de embeddings y recuperación (consumen cuota de Gemini):

```bash
RUN_GEMINI_TESTS=1 uv run python -m pytest tests/test_embeddings_integration.py tests/test_retrieval_integration.py -v -s
```

La fixture de recuperación construye el índice una vez por módulo y ejecución;
no persistimos los vectores entre ejecuciones. La suite de recuperación conserva
los fallos conocidos descritos en la sección 7.
