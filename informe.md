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

## Consultar la previsión del tiempo

Ahora necesito añadir a la aplicación la capacidad de responder a consultas sobre el tiempo en los lugares que el usuario quiere visitar. Hasta aquí obtengo la información del historial de la conversación y de los fragmentos recuperados del PDF, pero la previsión meteorológica no está disponible en estas fuentes. Para obtenerla necesito acceder a un proveedor externo que me facilite esta información bajo demanda.

Para ello utilizo *Function Calling*. Una vez recuperados los fragmentos del PDF, hago una llamada adicional a Gemini con la pregunta original, el historial reciente y los fragmentos recuperados. Además, le proporciono la descripción de una función llamada `get_weather` y los argumentos que necesita, el lugar y la fecha. Utilizo Pydantic para definir estos argumentos, generar el esquema JSON que envío al modelo y validar posteriormente los datos que recibo.

Gemini decide si necesita utilizar la herramienta para responder. Si es así, me devuelve el nombre de la función y los argumentos con los que debo ejecutarla. Para que pueda interpretar expresiones como «hoy» o «pasado mañana», le proporciono la fecha actual de Canarias.

Para consultar la previsión necesito conocer las coordenadas del lugar. Por simplicidad, he creado con ayuda de una herramienta de IA un [catálogo de 119 lugares](data/locations.json) a partir de los sitios mencionados en el PDF y otros relacionados con ellos, contrastando sus coordenadas con [OpenStreetMap](https://www.openstreetmap.org/copyright) y [GeoNames](https://open-meteo.com/en/docs/geocoding-api). Cargo el catálogo en memoria la primera vez que lo necesito y realizo la búsqueda desde Python para evitar enviar todo el catálogo al modelo en cada consulta y consumir tokens innecesariamente.

Una posible mejora sería obtener las coordenadas dinámicamente a partir del lugar identificado en el mensaje del usuario. Así podría ampliar la cobertura de la aplicación y evitar depender de un archivo que requiere mantenimiento y actualización.

Con las coordenadas y la fecha consulto la API de [Open-Meteo](https://open-meteo.com/), que permite obtener previsiones de hasta 16 días sin necesidad de credenciales adicionales para uso no comercial. Limito las invocaciones a tres por turno para controlar el número de peticiones externas.

Compruebo los datos recibidos y añado al contexto un mensaje con el rol `tool` que contiene la temperatura mínima, la máxima y la probabilidad máxima de precipitación. Cada resultado conserva el identificador de su llamada para que el modelo pueda distinguirlos cuando solicita varias consultas. Si alguna falla, le devuelvo el motivo del error para que pueda explicárselo al usuario.

Por último, vuelvo a llamar a Gemini para que genere la respuesta utilizando tanto los fragmentos recuperados de la guía como los resultados de la herramienta. Mantengo las citas del PDF para la información turística e identifico Open-Meteo como fuente de la previsión. Compruebo las citas y guardo en el historial únicamente la pregunta original y la respuesta final.

![Cómo se integra la consulta meteorológica con el RAG y la conversación](./images/weather.png)

## Conversar desde el navegador

Hasta ahora, para interactuar con el asistente, necesito realizar peticiones a la API a través de Swagger o directamente desde Python. Además, para mantener el hilo de la conversación, tengo que gestionar manualmente el identificador de cada conversación.

Para facilitar el uso de la aplicación, he desarrollado una interfaz de usuario (*frontend*) utilizando HTML, CSS y JavaScript. Por simplicidad, utilizo el propio FastAPI para servir la página web, evitando así tener que instalar otros frameworks o levantar un servidor adicional.

He diseñado una interfaz sencilla en forma de chat, con un campo de texto para escribir las preguntas, un botón para enviarlas, otro para reiniciar la conversación y una zona donde se muestra el historial de mensajes. También he incluido algunos ejemplos de preguntas para orientar al usuario.

Cuando el asistente utiliza información de la guía, adjunto a la respuesta las páginas del PDF que ha utilizado como fuente. Al hacer clic sobre ellas, se abre el documento directamente en la página correspondiente, permitiendo al usuario contrastar la información recibida.

En el siguiente esquema muestro cómo se comunican el *frontend* y el *backend* a través de los endpoints de FastAPI.

![Conexión entre el frontend y el backend](./images/chat_endpoints.png)

Para mejorar la experiencia de usuario, he decidido implementar el chat en modo *streaming*. De esta forma, el usuario puede empezar a leer la respuesta mientras Gemini continúa generándola, reduciendo así la sensación de espera.

Una de las dificultades que me he encontrado es que Gemini me devuelve una respuesta estructurada en formato JSON. Mientras el modelo está generando la respuesta, recibo un JSON incompleto. Para resolverlo, utilizo Pydantic para interpretar parcialmente el JSON que voy recibiendo y extraer únicamente el texto que quiero mostrar al usuario.

Al probar la aplicación, he observado que Gemini devuelve fragmentos de texto bastante grandes y muy seguidos, por lo que la respuesta aparece prácticamente de golpe. Para conseguir una escritura más fluida, utilizo en el *frontend* un *buffer* adaptativo que ajusta la velocidad de escritura en función de la cantidad de texto pendiente de mostrar. Una vez recibida la respuesta completa, compruebo su estructura con Pydantic y valido las citas antes de guardar el turno en el historial.

En el siguiente esquema muestro cómo se procesa la respuesta desde que Gemini comienza a generarla hasta que aparece en el chat.

![Funcionamiento del streaming y el buffer adaptativo](./images/streaming_paso_a_paso.png)
