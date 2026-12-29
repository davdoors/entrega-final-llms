# Informe de la entrega final LLMs

## Preparar el documento para hacer la busqueda semántica

Preparo el documento y lo guardo en SQLite para evitar repetir el procesamiento y consumir cuota del proveedor de IA cada vez que arranca la aplicación. Así, despues de reiniciar la app, se cargan desde la memoria texto, vector y metadatos (como fuente y página) sin tener que regenerarlos. Cuando llega una pregunta, simplemente se genera su embedding y lo comparo con los vectores guardados y se recupera los chunks mas relevantes. ![Flujo de datos](./images/pdf_preparation.png)
