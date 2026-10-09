# Trazabilidad del proyecto

## ¿Qué se está siguiendo?

La forma de trabajo del proyecto está ordenada por objetivos grandes y por etapas. Esto ayuda a mantener claro qué ya está funcionando, qué falta y cómo encaja cada parte.

## Objetivos principales

- Gestionar acceso y roles.
- Mantener un registro ordenado de las acciones.
- Preparar la base para cámaras y detección.
- Crear historial útil para administración y revisión.
- Dejar la solución preparada para etapas futuras.

## Estado actual

### Ya hecho

- entorno local,
- PostgreSQL,
- usuarios y permisos,
- administración básica,
- auditoría de acciones,
- paneles para administrador y guardia.
- cámaras simuladas mediante videos MP4 persistidos localmente;
- permisos de administración y auditoría de altas, cambios y retiros de videos;
- eliminación de cámaras con confirmación explícita y aviso de pérdida de video, análisis, detecciones, zonas, evaluaciones y alertas; POST protegido por CSRF, auditoría conservada y pruebas contra PostgreSQL en `test_video.py`, `test_analysis.py` y `test_zones.py`;
- reproducción de varias fuentes locales, pausa, avance y bucle;
- tema claro/oscuro persistente y disponible en el acceso.

### Pendiente

- cámaras conectadas,
- captura RTSP y ocupación real,
- reglas operativas avanzadas y validación en terreno,
- reportes más completos,
- respaldos y recuperación automatizados.

## Cómo se organiza el desarrollo

### Tema por horario y documento técnico (8 de octubre de 2026)

- `static/js/theme.js`: claro 09:00-20:59 y oscuro 21:00-08:59 según el equipo; cambio manual temporal, sincronización entre pestañas y recuperación al volver de suspensión. Sin cambiar APIs, permisos, datos ni esquema.
- `scripts/check_theme_ui.py`: comprobaciones de límites horarios con reloj controlado, transiciones sin recarga, foco, persistencia, expiración y almacenamiento bloqueado. `scripts/check_video_ui.py` conserva la regresión funcional y añade acceso/panel por horario.
- `docs/PROYECTO_Y_DECISIONES_TECNICAS.md`: inventario funcional, arquitectura, versiones observadas/declaradas, comparación cualitativa y justificación propuesta para informe; limitaciones y pendientes separados de resultados comprobados.

### Incremento 04: acceso accesible y avisos (7 de octubre de 2026)

Ajuste del 8 de octubre: columna lateral sustituida por panel superpuesto retraible, campana con contador y apertura ante nuevas alertas. Conserva API, sonidos, permisos e historial; no requiere migracion. Verificacion en `scripts/check_video_ui.py`.

- Acceso simplificado y ajustes compartidos de legibilidad, controles, teclado y temas. Se conservan autenticación, protección de intentos y permisos.
- Avisos laterales por sesión, con fecha, fuente, motivo y audio habilitado por el usuario. API autenticada y CSRF; historial técnico y revisión auditada.
- Reglas de persona >5 s y vehículo >30 s en zona restringida; sin afirmar identidad ni autorización. Migración aditiva 0008; registros anteriores conservados.
- Flujo de entrenamiento local independiente, comprobación del dataset, pesos y particiones, sin sustitución automática del modelo operativo.
- Pendientes: visitas/autorizaciones verificables, pérdida de imágenes de cámaras en vivo, monitor con navegador cerrado y precisión en terreno. Detalles en AVISOS.md y ENTRENAMIENTO.md.

### Incremento 04 parcial: zonas, alertas y PDF

| Solicitud | Implementación | Verificación |
|---|---|---|
| Retirar mensaje amarillo | Se retira el aviso del layout, sin cambiar seguridad HTTP/HTTPS | Test del panel y navegador |
| Zonas sin sitio piloto | `ParkingZone`, editor rectangular sobre MP4 y revisiones | `test_zones.py`, canvas y formulario en Edge |
| Alertas revisables | `ZoneEvaluation`, `PresenceAlert`, regla de presencia y decisión humana | Límites temporales, huecos, vacíos, permisos y auditoría |
| Exportación PDF | `reports.py`, ReportLab local y descarga privada por análisis | Extracción con pypdf, paginación y render con Poppler |

Migración 0007. El desarrollo usa MP4 y fixtures independientes de la base operativa. No se certifica ocupación, identidad de vehículo ni precisión. Ver ZONAS.md.

### Incremento 03 parcial: YOLO en MP4

Corrección del 2 de octubre: reanálisis en cola por procesador apagado. `runlocal` arranca web y procesador juntos, informa fallos y limpia sus procesos propios; el panel distingue espera de YOLO de conectividad a Internet. Regresiones: `test_completed_video_can_be_reanalyzed_after_worker_returns` y `operations/tests/test_runlocal.py`.

| Solicitud | Implementación | Verificación |
|---|---|---|
| Analizar videos localmente | `VideoAnalysis`, `DetectionFrame`, `VisionWorker`, migraciones 0004-0006 y comando `analyze_videos` | `operations/tests/test_analysis.py` y MP4 operativo |
| Separar web e inferencia | Cola PostgreSQL y bloqueo exclusivo del procesador | Pruebas de estados, cancelación y persistencia |
| Recuadros sincronizados | API privada por fuente y canvas sobre video | `scripts/check_video_ui.py` con muestras UI conocidas |
| Permisos y trazabilidad | SHA-256, motor, resolución, dispositivo y auditoría | Pruebas PostgreSQL de permisos y CSRF |

No se implementó ocupación por espacio ni se midió precisión. Preparación y licencias en VISION.md.

### Incremento 02 parcial: videos locales y tema

| Solicitud | Implementación | Verificación |
|---|---|---|
| Agregar varios MP4 como cámaras simuladas | `VideoSource`, migración 0003, formularios y rutas `/camaras/` | `operations/tests/test_video.py` |
| Monitorear videos locales | `/monitoreo/`, entrega autenticada por rangos, reproducción en navegador | Pruebas HTTP y `scripts/check_video_ui.py` |
| Modo oscuro funcional | Variables de color, tema antes del primer render y preferencia local | `scripts/check_video_ui.py` |

La reproducción por sí sola no analiza; el análisis se solicita explícitamente en el incremento 03. No genera disponibilidad ni ocupación. Los archivos permanecen fuera de Git.

La idea es avanzar por incrementos, para no mezclar funcionalidades complejas con la parte base del sistema. Esto reduce riesgo y permite comprobar cada paso antes de seguir.

## Importante

El proyecto sigue siendo un prototipo académico y no una solución lista para uso crítico sin más validación. La trazabilidad muestra el progreso real, no promesas futuras.
