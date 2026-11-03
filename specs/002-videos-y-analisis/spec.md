# 002 Videos MP4 y análisis local

Documentada el 10 de octubre de 2026. **Retrospectiva**, base `089a4d6`. Fuente: pedidos de agregar MP4, integrar YOLO y corregir reanálisis en espera; código de video, análisis y arranque. No autoriza nuevos cambios.

## Necesidad, actores y datos

Monitorear fuentes simuladas y analizar repetidamente el mismo archivo sin bloquear la web. El administrador carga/edita/desactiva/elimina fuentes y solicita/cancela análisis; el guardia reproduce y consulta análisis de fuentes habilitadas; anónimos no acceden a archivos. La biblioteca actual muestra a usuarios autenticados metadatos también de fuentes deshabilitadas, sin habilitar su reproducción privada al guardia. La eliminación confirmada incluye las relaciones de la spec 003; desactivar permite conservarlas.

Entidades: `VideoSource`, `VideoAnalysis`, `DetectionFrame`, `VisionWorker`; archivos bajo `MEDIA_ROOT`, pesos locales fuera de Git. Estados: cola, ejecución, completado, fallido o cancelado. Excluye RTSP, transcodificación automática, identidad, seguimiento de vehículos únicos y ocupación real.

## Requisitos y aceptación

| ID | Comportamiento existente | Criterios observables |
|---|---|---|
| RF-002-01 | Gestionar biblioteca MP4 con validación y auditoría | Cargas válidas persisten; extensión/cabecera/tamaño inválidos se rechazan; fallo de guardado no deja archivo huérfano; guardia no modifica |
| RF-002-02 | Entregar y reproducir archivos privados | Sesión/permisos se verifican en servidor; GET/HEAD y rangos válidos funcionan; rangos inválidos se rechazan; pausa, avance y bucle conservan funcionamiento |
| RF-002-03 | Encolar, cancelar y repetir análisis | No hay dos trabajos activos para una fuente; análisis completado permite reintento sin recargar MP4; falta de procesador deja espera explícita; cancelación impide escrituras tardías |
| RF-002-04 | Persistir muestras y sincronizar cajas | Tiempos reales monótonos, muestras vacías incluidas; cajas se asocian a fuente/análisis correcto; error de decodificación no inventa resultados; overlays siguen reproducción/seek |
| RF-002-05 | Coordinar arranque web/procesador local | `runlocal` inicia ambos o reutiliza procesador existente; no detiene un procesador ajeno al salir; falla explícitamente ante base ausente/puerto ocupado y limpia procesos propios |
| RF-002-06 | Eliminar una cámara solo tras confirmación explícita de administrador | GET/cancelar/POST sin `confirm_delete=yes` conservan datos; POST con CSRF y confirmación elimina cámara, MP4, análisis, detecciones, zonas, evaluaciones y alertas/revisiones, preservando auditoría y otras cámaras; rollback de BD conserva datos ante fallo; workers no recrean resultados de fuente eliminada |
| RNF-002-01 | Mantener procesamiento local, reproducible y separado | No descargar pesos al arrancar; guardar hash/modelo/motor/resolución/dispositivo con resultados; no ejecutar inferencia en peticiones web ni convertir un análisis exitoso en afirmación de precisión |

## Compatibilidad y límites

Conservar API privada, rangos HTTP, cola PostgreSQL, bloqueo asesor y metadatos históricos mientras no se confirme eliminación. La eliminación es permanente, no una forma de desactivar: no permite regenerar reportes de la cámara; PDF ya descargados no se borran. Un MP4 abierto/bloqueado por Windows puede quedar pendiente de limpieza tras commit. No se garantiza recuperación sin respaldo. La reproducción no implica análisis en vivo. El muestreo configurado de 5/s no es una promesa de rendimiento. Sin observación no significa libre. Dependencias funcionales: acceso de 001 y evaluaciones de 003.

Pendiente: rendimiento CPU/múltiples cámaras, RTSP y precisión con referencia anotada. Aceptación formal de esta descripción: pendiente. [Plan](plan.md), [tareas](tasks.md), [validación](validation.md).
