# Posibles mejoras de ParkVision IA

Fecha: 10 de octubre de 2026. **Propuestas, no tareas de implementación autorizadas.** El orden siguiente es una recomendación técnica, no un compromiso de fechas. La adopción documental actual no activa este roadmap.

| Prioridad propuesta | Mejora | Qué ya existe | Qué falta decidir o conseguir | Primer paso documental |
|---|---|---|---|---|
| 1 | Evaluación y mejora de YOLO | Detector y CLI local | Videos autorizados, etiquetas, particiones, clases, recursos y umbrales acordados | Revisar [spec 004](../specs/004-entrenamiento-y-evaluacion/spec.md) |
| 2 | Visitas y autorizaciones verificables | Alertas con requiere revisión | Quién autoriza, vínculo con plaza/visita, duración, cambios, privacidad y auditoría; no asumir identificación visual | Nueva spec cuando el usuario elija ese alcance |
| 3 | Cámaras en vivo y pérdida de observación | MP4 y estados del procesador | Fuente/códec, hardware, reconexión, credenciales protegidas y condiciones de prueba | Especificar captura antes de alerta de desconexión |
| 4 | Ocupación por plaza | Rectángulos y presencia temporal | Catálogo de plazas, estado no observado, calibración, estabilidad y verdad de referencia | Separar ocupación física de reserva administrativa |
| 5 | Validación de usabilidad | Login legible, tema y avisos | Participantes autorizados, tareas y criterios con guardias mayores | Diseñar prueba diurna/nocturna y registrar hallazgos |
| 6 | Operación y recuperación | Guía de respaldo y arranque | Prueba completa de restauración, retención y límites de almacenamiento | Plan aislado de recuperación, sin sobrescribir operación |
| 7 | Avisos con navegador cerrado y reportes agregados | Polling por sesión y PDF por análisis | Monitor independiente, canales, destinatarios, frecuencia y métricas válidas | Definir comportamiento y permisos antes de dependencias |

Una idea se traslada a una spec solo al definir el alcance solicitado; su ejecución requiere autorización. No se asignan capacidades de tiempo real, precisión o número de cámaras sin mediciones.

Prerrequisito completado el 10 de octubre: T-002-06, adaptación autorizada de la regresión UI de eliminación, verificada con fixtures sin cambiar la función. Evidencia en [validación 002](../specs/002-videos-y-analisis/validation.md).
