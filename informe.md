# Informe de la entrega final LLMs

## Preparar el documento para hacer la busqueda semántica

Preparo el documento y lo guardo en SQLite para evitar repetir el procesamiento y consumir cuota del proveedor de IA cada vez que arranca la aplicación. Así, despues de reiniciar la app, se cargan desde la memoria texto, vector y metadatos (como fuente y página) sin tener que regenerarlos. Cuando llega una pregunta, simplemente se genera su embedding y lo comparo con los vectores guardados y se recupera los chunks mas relevantes. ![pdf_preparation](./images/pdf_preparation.png)

## Responder preguntas con la guía

Recibo la pregunta a través de la API y cargo el índice guardado, comprobando que corresponde al documento y a la configuración actual. Recupero los fragmentos más parecidos a la pregunta y los envío al modelo con su archivo, página e identificador. Uso las instrucciones del asistente turístico junto con reglas generales para responder solo con la información disponible. El contenido de la guía se trata como datos de consulta, aunque incluya texto que parezca una instrucción.

Pido al modelo una respuesta estructurada que indique si hay evidencia suficiente y qué fragmentos utiliza. Antes de devolverla, compruebo que los identificadores citados existen entre los fragmentos recuperados y que una respuesta marcada como fundamentada tiene citas. A partir de esas referencias preparo las fuentes con el nombre del archivo y la página para poder consultarlas. Esta comprobación valida las referencias; no garantiza por sí sola que la interpretación del modelo sea correcta.

Cuando la guía no contiene la información necesaria, la respuesta debe reconocerlo sin completar los huecos con conocimiento externo. Tampoco utilizo el documento para afirmar precios, horarios o condiciones actuales. Si falla la configuración, el índice o el proveedor, devuelvo un error que orienta sobre el problema sin mostrar credenciales ni detalles de la petición. ![rag_answer](./images/rag_answer.png)

## Mantener el hilo de la conversación

Para mantener el hilo de la conversación, guardo en memoria un historial independiente para cada conversación. Lo organizo en turnos que incluyen una pregunta del usuario y la respuesta del asistente.

Para limitar el consumo de tokens, envío al modelo como máximo los tres últimos turnos. Con `tiktoken`, el tokenizador de OpenAI, estimo cuántos tokens ocupan. Como el recuento puede diferir del de Gemini, dejo un margen de seguridad del 30 % sobre los 2.000 tokens que he reservado para el historial. Si supero los 1.400 tokens estimados, voy quitando del contexto los turnos más antiguos hasta quedar dentro del límite.

Cuando hay contexto previo, hago una primera llamada a Gemini. En el prompt le pido que reformule la pregunta con la información del historial que haga falta para entenderla por sí sola. Así, por ejemplo, «¿Qué me recomiendas allí?» puede convertirse en «¿Qué miradores puedo visitar en el Teide?».

Genero el embedding de la pregunta reformulada y lo comparo con los embeddings de los fragmentos del PDF que guardé en SQLite. Así recupero los fragmentos más relevantes. Si es la primera pregunta, hago la búsqueda directamente con la pregunta original.

Por último, vuelvo a llamar al mismo modelo de lenguaje con un prompt diferente. Le envío la pregunta original, el contexto reciente y los fragmentos recuperados de la guía. Le pido que se base en esos fragmentos para responder y que cite los que ha utilizado. Compruebo las citas, guardo el turno y devuelvo la respuesta al usuario a través de la API.

![Cómo se utiliza el historial para buscar en la guía y responder](./images/conversation.png)
