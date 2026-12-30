# Revisión documental

Ocho consultas independientes al endpoint /rag. Configuración y fragmentos completos en documental_results.json. Criterios y preguntas fijados antes de consultar en PLAN.md. Reintentos del SDK desactivados mediante parches limitados al ejecutor, sin cambios de código de la aplicación. sandbox_connection_failures.json conserva el intento sin acceso de red, ocho errores de conexión anteriores a la recuperación. Ejecución posterior con acceso de red, ocho HTTP 200, una búsqueda y una generación por caso.

| Caso | Páginas recuperadas | Citas respaldadas / emitidas | Contenido mínimo completo | Observación |
|---|---|---|---|---|
| 1 | 3, 4, 9, 11 | 1/1 | Sí | Peculiaridad del reloj respaldada por página 3. |
| 2 | 4, 24, 25, 3 | 1/1 | Sí | Restaurante y plato correctos. |
| 3 | 10, 11, 9, 8 | 3/3 | Sí | Incluye dificultad, marea y corrientes; p9 respalda Bollullo. |
| 4 | 12, 12, 11, 24 | 2/2 | Sí | Añade visitas presentes en la guía. Presenta entrar al Parque del Drago con mayor certeza que el «creo» original. |
| 5 | 15, 16, 5, 12 | 1/1 | Sí | Carretera y mirador correctos. |
| 6 | 21, 21, 22, 16 | 1/1 | Sí | Las cuatro actividades están respaldadas. |
| 7 | 22, 14, 21, 12 | 1/1 | No | Conserva incertidumbre sobre restricciones, pero omite la posible reserva requerida, incluida en el mínimo esperado. |
| 8 | 25, 24, 24, 11 | 1/1 | Sí | Establecimiento y tres recomendaciones correctos. |

Acierto entre cuatro fragmentos recuperados 8/8. Cobertura de páginas esperadas 9/9, completa en los ocho casos. Citas respaldadas 11/11, contadas por identificador de fragmento emitido, aunque compartan página. Este indicador mide respaldo temático de la cita, no garantiza integridad ni conservación de todos los matices de la respuesta.

Contenido mínimo completo 7/8. Aplicando conservadoramente el criterio de respuesta satisfactoria, 6/8: se excluyen Q7 por omisión y Q4 por elevar a certeza la posibilidad de entrada al Parque del Drago. Q4 conserva el contenido mínimo solicitado y sus citas tienen respaldo, pero la formulación adicional necesita matiz. No ajustar criterios ni preguntas después de observar estos resultados. No se ha corregido ni repetido ningún caso.

Muestra manual pequeña sobre el documento actual, sin comprobación de actualidad externa, sin juez LLM. No se registraron tokens ni facturación, por lo que las 16 solicitudes previstas no equivalen a un coste monetario medido. El tiempo total por caso se guarda como observación, no como benchmark de latencia.
