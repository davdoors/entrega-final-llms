# Informe de la entrega final LLMs

He desarrollado un asistente turístico para ayudar a planificar una visita a Tenerife. Mi objetivo es que el usuario pueda preguntar qué visitar, comprobar en qué páginas de la guía se basa cada recomendación y consultar la previsión del tiempo sin perder el hilo de la conversación.

He construido la aplicación ladrillo a ladrillo, incorporando nuevas funcionalidades sobre las que ya tenía implementadas. A medida que terminaba cada una de ellas, iba redactando el apartado correspondiente de este informe. Por este motivo, el documento sigue el mismo orden en el que he desarrollado la aplicación, desde la preparación de la guía hasta la implementación del chat, la evaluación de las respuestas y las mejoras en su presentación.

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

Con esta prueba compruebo cómo utiliza el asistente el historial para completar la información que falta en un mensaje. Cuando el usuario dice «allí», necesita recuperar el lugar mencionado anteriormente. También debe distinguir qué datos conserva y cuáles cambian cuando el usuario introduce una localidad o una fecha nueva.

| Pregunta en la misma conversación | Resultado registrado | Qué permite comprobar |
|---|---|---|
| ¿Qué temperaturas y probabilidad de precipitación se prevén hoy en Puerto de la Cruz? | Previsión de Open-Meteo para Puerto de la Cruz | Invocación de la herramienta con lugar y fecha |
| ¿Y mañana allí? | Nueva previsión para Puerto de la Cruz | Conservación del lugar y cambio de fecha |
| ¿Y en La Laguna pasado mañana? | Previsión para San Cristóbal de La Laguna | Cambio de lugar e interpretación de una fecha relativa |
| ¿Qué tiempo hará en Adeje el 2 de marzo de 2030? | Error controlado por fecha fuera del horizonte disponible | Gestión de una fecha no admitida |
| ¿Qué tiempo hará mañana en el pico del Teide? | Previsión para la cumbre, con referencia a 3715 m | Selección del punto concreto del catálogo |
| ¿Qué tiempo hará mañana en Candelaria, Tenerife? | Error controlado por lugar fuera del catálogo | Reconocimiento del límite de cobertura |

Los resultados de la tabla muestran ese comportamiento en la secuencia evaluada. La función `test_real_weather_conversation`, definida en [tests/test_rag_integration.py](tests/test_rag_integration.py), comprueba una ejecución de la herramienta por pregunta, la localidad devuelta, la identificación de Open-Meteo y el tratamiento de los errores. El alcance de esta prueba no incluye contrastar automáticamente todas las cifras y fechas de las respuestas ni reproducir una caída del proveedor.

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


## Evaluar las respuestas documentales

| Pregunta evaluada | Páginas esperadas | Páginas recuperadas | Citas respaldadas | Valoración |
|---|---|---|---|---|
| Peculiaridad del reloj de la Concepción de La Laguna | 3 | 3, 4, 9, 11 | 1/1 | Satisfactoria |
| Restaurante y plato recomendado en La Laguna | 4 | 4, 24, 25, 3 | 1/1 | Satisfactoria |
| Precauciones en las playas de La Orotava | 10 y 11 | 10, 11, 9, 8 | 3/3 | Satisfactoria |
| Visitas en Icod y piscinas de Garachico | 12 | 12, 12, 11, 24 | 2/2 | Contesta lo solicitado, pero presenta la entrada al Parque del Drago con mayor certeza que la guía |
| Carretera y mirador para subir al Teide | 15 | 15, 16, 5, 12 | 1/1 | Satisfactoria |
| Actividades en Los Gigantes | 21 | 21, 21, 22, 16 | 1/1 | Satisfactoria |
| Alternativa al barranco de Masca e incertidumbre sobre su acceso | 22 | 22, 14, 21, 12 | 1/1 | Omite la posible necesidad de reserva |
| Arepera y platos recomendados | 25 | 25, 24, 24, 11 | 1/1 | Satisfactoria |

*Las páginas siguen la numeración del PDF desde 1. Una página puede aparecer varias veces porque se recuperan fragmentos distintos de ella. Las citas se cuentan por fragmento citado.*

![Resultados de la evaluación documental](./evaluation/documental_summary.svg)

En el gráfico resumo los resultados con cinco indicadores. El acierto entre los cuatro fragmentos indica si encuentro al menos una página esperada para cada pregunta. La cobertura comprueba si recupero todas las páginas necesarias; cuento nueve porque una pregunta requiere dos páginas. Las citas respaldadas corresponden a los once fragmentos citados que he revisado manualmente. Por último, distingo las respuestas que incluyen todo el contenido mínimo de aquellas que también conservan los matices de la guía y considero satisfactorias. Cada indicador utiliza su propio denominador.

Para evaluar la búsqueda documental, preparo ocho preguntas y fijo las páginas esperadas y el contenido mínimo antes de consultar al modelo. Ejecuto cada pregunta de forma independiente, sin historial, y mantengo la configuración actual de cuatro fragmentos por búsqueda. Después reviso manualmente si las páginas recuperadas contienen la información necesaria, si las citas respaldan la respuesta y si esta responde de forma completa sin añadir afirmaciones sin respaldo.

Los resultados me permiten distinguir la calidad de la recuperación de la calidad de la respuesta. En esta muestra, el buscador encuentra todas las páginas esperadas y las citas tienen respaldo documental. Sin embargo, citar una fuente adecuada no garantiza conservar todos sus matices ni incluir toda la información solicitada. Por ello, considero satisfactorias seis de las ocho respuestas y mantengo señaladas las dos limitaciones de la tabla. Con estos resultados no encuentro motivos suficientes para cambiar la fragmentación. La muestra es pequeña y seleccionada manualmente, por lo que no permite estimar la fiabilidad general del asistente ni comprobar la actualidad de la guía.


## Mejora adicional de la presentación de las respuestas

Después de probar la aplicación, decido mejorar la presentación del texto para facilitar la lectura. Incorporo una opción de formato mejorado con párrafos breves, listas, negritas y emojis puntuales. También separo los datos meteorológicos en líneas diferentes.

Para conseguirlo, añado instrucciones de presentación al prompt de la respuesta final y adapto el chat para mostrar ese formato durante el streaming. Utilizo un conjunto limitado de Markdown y escapo el HTML recibido antes de mostrarlo.

Al probar esta presentación, percibo una mayor espera antes de que aparezca la respuesta. Añado un checkbox para alternar entre el formato mejorado y el texto sencillo, aunque no he realizado una comparación controlada que permita afirmar que el segundo sea siempre más rápido. Los tiempos registrados muestran que parte de la espera corresponde a las consultas previas al modelo.

Mantengo ambas opciones en la entrega y dejo una optimización más profunda del tiempo de respuesta para continuar el proyecto en mi tiempo libre, fuera del alcance de este trabajo.
