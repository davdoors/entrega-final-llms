# Informe de la entrega final LLMs

## Preparar el documento para hacer la busqueda semántica

Preparo el documento y lo guardo en SQLite para evitar repetir el procesamiento y consumir cuota del proveedor de IA cada vez que arranca la aplicación. Así, despues de reiniciar la app, se cargan desde la memoria texto, vector y metadatos (como fuente y página) sin tener que regenerarlos. Cuando llega una pregunta, simplemente se genera su embedding y lo comparo con los vectores guardados y se recupera los chunks mas relevantes. ![pdf_preparation](./images/pdf_preparation.png)

## Responder preguntas con la guía

Recibo la pregunta a través de la API y cargo el índice guardado, comprobando que corresponde al documento y a la configuración actual. Recupero los fragmentos más parecidos a la pregunta y los envío al modelo con su archivo, página e identificador. Uso las instrucciones del asistente turístico junto con reglas generales para responder solo con la información disponible. El contenido de la guía se trata como datos de consulta, aunque incluya texto que parezca una instrucción.

Pido al modelo una respuesta estructurada que indique si hay evidencia suficiente y qué fragmentos utiliza. Antes de devolverla, compruebo que los identificadores citados existen entre los fragmentos recuperados y que una respuesta marcada como fundamentada tiene citas. A partir de esas referencias preparo las fuentes con el nombre del archivo y la página para poder consultarlas. Esta comprobación valida las referencias; no garantiza por sí sola que la interpretación del modelo sea correcta.

Cuando la guía no contiene la información necesaria, la respuesta debe reconocerlo sin completar los huecos con conocimiento externo. Tampoco utilizo el documento para afirmar precios, horarios o condiciones actuales. Si falla la configuración, el índice o el proveedor, devuelvo un error que orienta sobre el problema sin mostrar credenciales ni detalles de la petición. Por ahora cada pregunta es independiente, sin guardar historial de conversación. ![rag_answer](./images/rag_answer.png)
