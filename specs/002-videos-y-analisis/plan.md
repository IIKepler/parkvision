# Plan 002

[Spec](spec.md). Mapa retrospectivo; no ejecutar instalación, inferencia ni migraciones como consecuencia de documentarlo.

| Requisitos | Archivos existentes | Integración a conservar |
|---|---|---|
| RF-002-01, RF-002-02 | [video.py](../../operations/video.py), [forms.py](../../operations/forms.py), [app.js](../../static/js/app.js) | Archivo privado, validación, permisos y reproducción |
| RF-002-03 | [analysis.py](../../operations/analysis.py), [models.py](../../operations/models.py) | Cola, unicidad de trabajo activo, cancelación y API |
| RF-002-04, RNF-002-01 | [vision.py](../../operations/vision.py), [analysis.js](../../static/js/analysis.js) | OpenCV/YOLO en proceso separado; cajas y muestras sincronizadas |
| RF-002-05 | [runlocal.py](../../operations/management/commands/runlocal.py), [analyze_videos.py](../../operations/management/commands/analyze_videos.py) | Arranque, bloqueo y limpieza de procesos propios |
| RF-002-06 | [video.py](../../operations/video.py), [camera_delete.html](../../templates/operations/camera_delete.html), [vision.py](../../operations/vision.py), [zones_engine.py](../../operations/zones_engine.py) | Confirmación, eliminación transaccional de dependencias, archivo tras commit y descarte de trabajos desaparecidos |

## Datos y contratos

No cambiar URLs de [config](../../config/urls.py), formatos de cajas ni estados de análisis. La fuente de pesos es local, confiable y explícita. Los nuevos análisis no reescriben la procedencia de los anteriores. La eliminación confirmada del 9 de octubre borra dependencias protegidas explícitamente dentro de una transacción; no cambia sus relaciones de esquema. El archivo se intenta retirar tras commit. No introducir SQLite, servicio remoto o nueva cola.

Migraciones de esta entrega: ninguna. Recuperación operativa existente en [VISION](../../docs/VISION.md) y [RECUPERACION](../../docs/RECUPERACION.md); no borrar un MP4 para solucionar un procesador detenido.

## Verificación futura y riesgos

Antes/después de cambios autorizados: `operations.tests.test_video`, `operations.tests.test_analysis`, `operations.tests.test_runlocal` contra PostgreSQL, y suite UI. Usar MP4 sintético y detector controlado para regresiones deterministas; reservar exactitud de YOLO para la spec 004.

## T-002-06: adaptación de la prueba UI

Autorizada por el usuario el 10 de octubre mediante «Hagámoslo», tras proponer esta tarea como siguiente paso. Modificar únicamente `scripts/check_video_ui.py` y su documentación de seguimiento. No cambiar vistas, templates, permisos, API, datos operativos ni esquema.

La prueba debe seleccionar la cámara sintética editada, abrir `Eliminar`, comprobar la advertencia y capturar la confirmación en claro/oscuro y escritorio/móvil. Cancelar y enviar sin confirmar deben conservar ambas fuentes; el navegador debe exigir el checkbox y el servidor rechazar una petición sin confirmación aunque tenga CSRF válido. Solo la confirmación explícita debe retirar la fuente seleccionada y mantener la otra disponible. Conservar el resto de regresiones de la suite.

Comprobar backend y suite UI antes/después en PostgreSQL de QA, con MP4 sintéticos y servidor temporal. El fallo previo esperado es el selector antiguo `Retirar`; registrar el resultado real, no asumirlo. Ruff y revisión de diff completan los controles. Recuperación del cambio: revertir únicamente este ajuste del script, preservando los cambios documentales anteriores; no hay migración.

Riesgos: mezclar tiempo del video con hora real, mantener cajas después de muestra vacía, duplicar workers y confundir heartbeat reciente con proceso activo. No se propone aquí modificar su resolución existente.
