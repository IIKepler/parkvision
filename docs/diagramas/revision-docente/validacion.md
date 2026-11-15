# Verificación de las figuras · 11 de noviembre de 2026

| Comprobación | Resultado y alcance |
|---|---|
| Fuentes del docente | Lectura del XML de comentarios y sus anclajes en el Word original. Correspondencia de los 12 ID solicitados, el capítulo III revisado, la hoja Supuestos y la copia de trabajo en el [README](README.md). |
| Fuentes Archify | 15 JSON y sus correspondientes HTML. Archify 3.0.1 ejecutó `finalize` con perfil showcase. Se comprobaron especificación, entrega, comprobación estricta del artefacto y ejecución en navegador para cada figura. El [registro de huellas](comprobaciones.json) identifica las versiones entregadas. |
| Impresión | 15 SVG vectoriales con texto y 15 PNG de 2.280 px de ancho. Renderizados en Edge. Comprobación de las cajas de texto contra los límites de cada SVG y revisión visual de las hojas. |
| Word | Inserción real de los PNG con proporción fija a 17 cm en un documento A4 separado, con pie de figura. Word paginó 15 imágenes en 15 páginas. Se revisó su exportación PDF, incluidas las salidas de compuertas, las cardinalidades y la nota de PT-06. |
| BPMN | Colaboraciones BPMN con coordenadas DI y procesos llamados del registro, la validación y la recuperación. Comprobación estructural de IDs, referencias, secuencias dentro de cada proceso y mensajes entre participantes. La prueba no incluyó importación en el modelador del docente ni ejecución de un motor BPMN. |
| Diccionario | 27 tablas de las apps y sus relaciones intermedias en el estado de migraciones de Django, con tipos del backend PostgreSQL. Nueve tablas de diseño propuestas. Inspección de esquema declarativo, sin consultar datos personales ni ejecutar una migración. |
| Consistencia | Seguimiento de V-01 por autorización, estancia, observación en residentes, incertidumbre, escalamiento, cierre y proyección remota. Los detalles del recorrido y los límites del código están en el [README](README.md). |

Las figuras verifican el diseño documental. Las pruebas de aplicación citadas en 012 son históricas. La carga sostenida de cuatro cámaras con inferencia, la recuperación ante fallos del servidor, la configuración de VPN, las capacidades de hardware y la aceptación del docente requieren ensayos y decisiones del proyecto.
