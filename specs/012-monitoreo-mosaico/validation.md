# Validación 012

## Evidencia vigente · ejecución autorizada 09-11-2026

El usuario aprobó el alcance conjunto 012 + 011 con «Si». Código implementado; aceptación del usuario pendiente. Las secciones de propuesta que siguen se conservan como registro previo a esa aprobación.

| Comprobación ejecutada | Resultado y evidencia privada/local |
|---|---|
| Línea base PostgreSQL | 172 pruebas aprobadas antes de implementación. No se usó SQLite. |
| Regresión final PostgreSQL | 194 pruebas de accounts/operations aprobadas (38,702 s en la última ejecución de cierre). `runtime/qa012-tests.log`. Incluye pruebas previas de acceso, roles, CSRF, MP4, zonas, visitas, alertas y PDF. |
| Casos nuevos | `operations/tests/test_monitor_increment.py`: ensure idempotente/concurrente; bloqueo de manual/finalizado/geometría incompatible; lectura sin mutaciones; denominadores/cobertura; guardia sin payload administrativo; paginación; MJPEG fragmentado/cola acotada/redirección rechazada; permisos/CSRF; 2/3 s; huecos y alertas únicas; imagen caducada/secuencia/generación; prioridad vivo sin falso stalled MP4. |
| Mosaico y cámara sintética en Edge | `scripts/check_monitor_grid_ui.py`: cuatro fichas y reproducción simultánea, estados rojo/verde, pausa/reutilización, detalle/Escape/foco, paginación, simulación manual preservada; paneles por rol; configuración local, zona, imagen/detección, caducidad y parada. 23 capturas finales a 320/390/768/1366/1440 px, ambos temas, sin desbordamiento. Edge 157.0.4341.42. Informe `runtime/ui/monitor012/report.json`, log `runtime/qa012-ui.log`; sin errores JS en recorrido aprobado. Matriz estrecha final aprobada en el mismo informe. |
| Tamaño del mosaico | A 100 %, cuatro fichas completas a 1366×768 y 1440×900, ambos temas. Rectángulos medidos por DOM en `report.json`, no solo estimación visual. Móvil 390 px en una columna. |
| Visitas en sección propia | `scripts/check_visit_workspace_ui.py`: registrar minutos/horas, duplicado, avance, vencimiento, reconocer, salida confirmada, detalle/foco, fuentes no listas; ambos roles y temas a 1440/768/390. 26 capturas, sin errores JS ni overflow. `runtime/ui/visit-workspace/report.json`. |
| Inferencia real local de humo | `scripts/check_live_inference.py` aprobado: carga pesos locales existentes en subprocesso, infiere un JPEG sintético y devuelve lista válida. Bloqueo GPU PostgreSQL. No mide exactitud, no cambia modelo, no descarga ni entrena. `runtime/qa012-inference.log`. |
| Migración y recuperación | `scripts/verify_monitor_migration.py --apply`: backup custom privado, restauración a DB nueva, SHA-256 por contenido de 27 tablas/8.694 filas anteriores, igualdad antes y después de migrar restauración y operativa. 0013/0014 aplicadas. Informe `runtime/backups/increment012_20261109_214653/report.json`. Backup y DB de recuperación conservados. |
| Comprobaciones estáticas | `manage.py check`, `pip check`, `ruff check accounts operations config scripts` aprobados. `git diff --check` sin errores de espacios. Barrido adicional `ruff check .` detectó 50 hallazgos preexistentes en scripts históricos `.archify/`; no se modificaron. |
| Arranque local | `runlocal` reiniciado tras los estilos finales; `/acceso/` responde HTTP 200. Bloqueos PostgreSQL confirman worker MP4 y worker vivo activos. showmigrations confirma 0013/0014; `makemigrations --check --dry-run` con acceso PostgreSQL: No changes detected. Cámara aún sin endpoint real. |

Incidencias corregidas durante verificación: bloqueo nullable de PostgreSQL en ensure (limitado a la fila propia), entrega privada de JPEG sin mantener handles abiertos, controles de vivo deshabilitados hasta cargar generación/revisión, consistencia de reloj UTC de captura/validación y altura del mosaico con controles de búsqueda en detalle. No se debilitaron permisos, CSP, frescura o umbrales para pasar pruebas. Pruebas de presentación antiguas ajustadas únicamente a rutas/composición aprobadas.

### Límites y pruebas no ejecutadas

- El usuario respondió que no conoce aún la aplicación/URL Android. No hubo teléfono, red real, corte/reconexión Wi-Fi, maqueta, precisión ni piloto. La guía de configuración está en la pantalla y en el manual. Fixture y smoke no equivalen a validación física.
- No benchmark sostenido de CPU/GPU/memoria/FPS ni prueba de múltiples cámaras vivas (fuera de alcance). Se comprobó funcionalmente cuatro decodificadores MP4; no se promete capacidad para cualquier resolución/equipo.
- Zoom nativo del navegador al 200 % y evaluación con guardias mayores pendientes. Teclado/foco y tamaños responsivos sí tienen comprobaciones descritas arriba.
- El runner histórico `check_parking_ui.py` mantiene expectativas del flujo previo de inicio manual; no se declara ejecutado como regresión de 012. Sus casos backend se conservaron; mosaico/manual se ejercitan con el runner nuevo y visitas con su runner adaptado.
- La aceptación visual/funcional del usuario no se infiere de los tests. T-012-09 permanece pendiente; el incremento no se declara validado físicamente.

Uso y reversión funcional sin borrar historia: [manual](../../docs/MONITOREO_MOSAICO_VIVO.md).

## Registro histórico de la propuesta

Fecha: 09-11-2026. Estado funcional: NO implementado ni probado. Aceptación del usuario: pendiente.

## Inspección actual

Base `21582c1856b061093cdb851de57e1780fd1e1be4`, rama main, árbol limpio al iniciar. Lectura de AGENTS/README, estado/SDD/alcance/trazabilidad/validación, índice, specs 007/010/011 y sus planes/tareas/evidencia. Contraste con vistas, templates, scripts de reproducción/análisis, modelos/rutas y dependencias. La cámara en vivo sigue sin código. La especificación registra diferencias del HUD y documentos históricos sin sobrescribirlas.

Comprobaciones de la revisión inicial del mismo día, antes de esta propuesta: Python 3.12.4 y versiones instaladas consultadas con importlib.metadata; `python -B -m pip check` aprobado; `python -B manage.py check` aprobado. No son pruebas del incremento. No se ejecutaron suites de PostgreSQL, navegador, streams, YOLO, migraciones, entrenamiento o cambios de servicios. No se verificó conectividad ni versión del servidor PostgreSQL en esta fase.

## Matriz prevista

| Requisito | Caso | Esperado | Estado |
|---|---|---|---|
| RF-012-01/02 | 0, 1, 4 y 5 fuentes habilitadas; ambos roles | Fuentes reales distintas, cuatro fichas por página, detalle y vacío correctos | Pendiente |
| RF-012-01, RNF-012-01 | 1366×768 y 1440×900, 100 %, ambos temas | Cuatro imágenes y controles esenciales visibles sin scroll inicial; sin recorte ni texto diminuto | Pendiente |
| RNF-012-01 | 320/390/768 px, teclado y zoom 200 % | Una columna cuando corresponde, foco legible, detalle accesible y sin overflow horizontal de página | Pendiente |
| RF-012-03/04 | GET, play propio/nativo, doble click y dos pestañas | GET sin escrituras; ensure idempotente; una sesión compatible; conflictos explícitos | Pendiente |
| RF-012-03/04 | Sin zonas/análisis, sesión manual, finalizada o geometría cambiada | Revisión explícita sin tiempos ni inferencia; no conversión/reinicio ocultos | Pendiente |
| RF-012-04/07 | Play/pausa/búsqueda/fin, recarga, paginación y dos fuentes a ritmos diferentes | Relojes/canvas aislados, avance persistido correcto y sin saltos simulados | Pendiente |
| RF-012-05 | Registrar, cerrar, vencer, reconocer, historial y enlaces antiguos | Visitas accesibles por sección propia; reconocimiento no registra salida; reloj independiente y PDF conservado | Pendiente |
| RNF-012-02 | Anónimo/guard/admin/inactivo, CSRF y fuente oculta | Permisos del servidor y contratos conservados | Pendiente |
| RF-012-06, 011 | Capturador sintético y luego Android | Imagen reciente, origen vivo, reloj real, huecos y umbrales de 011; nunca libre por desconexión | Pendiente |
| RF/RNF-011 | Matriz completa de validation 011 | Endpoints acotados, privacidad, exclusión GPU, reconexión, plazos, persistencia y estados honestos | Pendiente |
| RNF-012-02 | Respaldo restaurado y migración desde esquema previo | Contenido anterior conservado; tablas nuevas esperadas; reversión sin borrar historia | Pendiente |
| RNF-012-03 | Cuatro MP4 reproduciendo y vivo en tarea separada | Registrar CPU/memoria/fluidez, número de decodificadores y solicitudes, sin garantías anticipadas | Pendiente |
| RF-012-08/09 | Polígono oblicuo, ocupado/libre/desconocido, búsqueda y ficha ampliada | Rojo/verde y texto coinciden con snapshot; desconocido sin verde/rojo; no cambiar geometría | Pendiente |
| RF-012-11 | Fixture ficticia: 3 ocupadas, 2 libres, 5 desconocidas | T=10; observadas=5; ocupación observada=60 %; cobertura=50 % | Pendiente |
| RF-012-11 | Sin zonas, sin sesión, historial múltiple, revisión incompatible y fuentes ocultas | Porcentajes sin datos correctos, sin duplicación ni zonas de entrada como plazas | Pendiente |
| RF-012-09/10/11 | Manual, MP4 a distinto cursor, pausa y señal viva caducada | Resúmenes separados, tiempos explícitos, ninguna cifra presentada como simultánea o actual sin evidencia | Pendiente |
| RF-012-09/11 | Más de 20 alertas, tipos diferentes, reconocidas/resueltas, revisión GET | Totales consistentes con listas, sin inferir vehículos únicos ni crear alertas/avanzar relojes en GET | Pendiente |
| RF-012-10, RNF-012-04 | Guard/admin por HTML y endpoint directo | Guardia sin datos administrativos en payload/DOM; admin con inventario, cobertura, cola y actividad real | Pendiente |
| RF-012-10, RNF-012-01/04 | Gráfico por cámara con lectores/teclado y temas | Tabla equivalente y denominadores visibles; cuatro fichas continúan cabiendo en Monitoreo | Pendiente |

## Comandos de referencia para ejecutar después de aprobar

En una consola QA con base PostgreSQL exclusiva y medios sintéticos, no contra una base operativa ni compartida con otra suite:

```powershell
.\.venv\Scripts\python.exe -B manage.py test accounts operations --noinput
.\.venv\Scripts\python.exe -B scripts/check_parking_ui.py
.\.venv\Scripts\python.exe -B scripts/check_visit_workspace_ui.py
.\.venv\Scripts\python.exe -B scripts/check_theme_ui.py
```

Los runners de mosaico/vivo todavía son propuestos. Preparar los estáticos necesarios en QA antes de navegador. Las pruebas de dispositivo dependen de la app/URL realmente disponibles, no de una URL de ejemplo.

## Límites

Comprobación documental inicial ejecutada el 09-11-2026, antes de la ampliación de métricas: 14 Markdown revisados, 88 enlaces locales resueltos, 10 requisitos y 10 tareas 012 sin IDs duplicados. `git diff --check` sin errores; Git advierte normalización CRLF/LF en algunos documentos existentes. El estado Git mostró solo los diez Markdown de seguimiento modificados y los cuatro nuevos de 012; sin cambios funcionales. La comprobación de enlaces incluyó los archivos nuevos, que no aparecen en `git diff --stat` hasta ser rastreados.

Ampliación posterior del mismo día: inspección de dashboard.html, views.dashboard, ParkingPlayback/Visit y notification_feed; fórmulas, separación por rol y casos negativos documentados. No se ejecutaron métricas ni consultas a datos operativos; los números del caso de prueba son ficticios, no mediciones del recinto.

Comprobación documental después de ampliar: 14 documentos, 89 enlaces locales correctos, 15 requisitos y 14 tareas 012 sin duplicados. `git diff --check` aprobado con los mismos avisos CRLF/LF. Cambios de esta ampliación limitados a los cuatro documentos 012, índice de specs, estado, decisiones y trazabilidad; no modifica código ni datos y conserva la propuesta anterior pendiente.

Sin medidas nuevas de precisión, desempeño, accesibilidad con mayores ni piloto. El éxito de pruebas sintéticas no acredita cámara Android ni autoriza cambios de pesos. Los materiales privados y resultados detallados se guardarán fuera de Git; aquí solo resumen verificable. Esta fase modifica documentación exclusivamente.

## Archivos cambiados en este incremento

Inventario del checkout; cambios sin commit. No incluye runtime, medios, respaldos, pesos ni secretos.

- [accounts/tests/test_access.py](../../accounts/tests/test_access.py)
- [config/settings.py](../../config/settings.py)
- [config/urls.py](../../config/urls.py)
- [docs/ALCANCE.md](../../docs/ALCANCE.md)
- [docs/DECISIONES.md](../../docs/DECISIONES.md)
- [docs/ESTADO_PROYECTO.md](../../docs/ESTADO_PROYECTO.md)
- [docs/MONITOREO_MOSAICO_VIVO.md](../../docs/MONITOREO_MOSAICO_VIVO.md)
- [docs/TRAZABILIDAD.md](../../docs/TRAZABILIDAD.md)
- [docs/VALIDACION.md](../../docs/VALIDACION.md)
- [operations/analysis.py](../../operations/analysis.py)
- [operations/live_state.py](../../operations/live_state.py)
- [operations/live_transport.py](../../operations/live_transport.py)
- [operations/live_views.py](../../operations/live_views.py)
- [operations/live_worker.py](../../operations/live_worker.py)
- [operations/management/commands/analyze_videos.py](../../operations/management/commands/analyze_videos.py)
- [operations/management/commands/monitor_live_camera.py](../../operations/management/commands/monitor_live_camera.py)
- [operations/management/commands/runlocal.py](../../operations/management/commands/runlocal.py)
- [operations/migrations/0013_live_camera.py](../../operations/migrations/0013_live_camera.py)
- [operations/migrations/0014_live_request_time.py](../../operations/migrations/0014_live_request_time.py)
- [operations/models.py](../../operations/models.py)
- [operations/monitor_metrics.py](../../operations/monitor_metrics.py)
- [operations/notifications.py](../../operations/notifications.py)
- [operations/parking_views.py](../../operations/parking_views.py)
- [operations/tests/test_monitor_increment.py](../../operations/tests/test_monitor_increment.py)
- [operations/tests/test_parking.py](../../operations/tests/test_parking.py)
- [operations/tests/test_runlocal.py](../../operations/tests/test_runlocal.py)
- [operations/tests/test_video.py](../../operations/tests/test_video.py)
- [operations/tests/test_visit_workspace.py](../../operations/tests/test_visit_workspace.py)
- [operations/views.py](../../operations/views.py)
- [operations/visit_views.py](../../operations/visit_views.py)
- [README.md](../../README.md)
- [scripts/check_live_inference.py](../../scripts/check_live_inference.py)
- [scripts/check_monitor_grid_ui.py](../../scripts/check_monitor_grid_ui.py)
- [scripts/check_visit_workspace_ui.py](../../scripts/check_visit_workspace_ui.py)
- [scripts/verify_monitor_migration.py](../../scripts/verify_monitor_migration.py)
- [specs/007-monitoreo-estacionamientos/spec.md](../../specs/007-monitoreo-estacionamientos/spec.md)
- [specs/010-visitas-simplificadas/spec.md](../../specs/010-visitas-simplificadas/spec.md)
- [specs/011-camara-en-vivo/plan.md](../../specs/011-camara-en-vivo/plan.md)
- [specs/011-camara-en-vivo/spec.md](../../specs/011-camara-en-vivo/spec.md)
- [specs/011-camara-en-vivo/tasks.md](../../specs/011-camara-en-vivo/tasks.md)
- [specs/011-camara-en-vivo/validation.md](../../specs/011-camara-en-vivo/validation.md)
- [specs/012-monitoreo-mosaico/plan.md](../../specs/012-monitoreo-mosaico/plan.md)
- [specs/012-monitoreo-mosaico/spec.md](../../specs/012-monitoreo-mosaico/spec.md)
- [specs/012-monitoreo-mosaico/tasks.md](../../specs/012-monitoreo-mosaico/tasks.md)
- [specs/012-monitoreo-mosaico/validation.md](../../specs/012-monitoreo-mosaico/validation.md)
- [specs/README.md](../../specs/README.md)
- [static/css/monitor_grid.css](../../static/css/monitor_grid.css)
- [static/js/analysis.js](../../static/js/analysis.js)
- [static/js/live_monitor.js](../../static/js/live_monitor.js)
- [static/js/monitor_grid.js](../../static/js/monitor_grid.js)
- [static/js/monitor_metrics.js](../../static/js/monitor_metrics.js)
- [static/js/parking.js](../../static/js/parking.js)
- [templates/base.html](../../templates/base.html)
- [templates/operations/dashboard_metrics.html](../../templates/operations/dashboard_metrics.html)
- [templates/operations/live_history.html](../../templates/operations/live_history.html)
- [templates/operations/live_monitor.html](../../templates/operations/live_monitor.html)
- [templates/operations/monitor_grid.html](../../templates/operations/monitor_grid.html)
- [templates/operations/monitor_tile.html](../../templates/operations/monitor_tile.html)
- [templates/operations/visit_center.html](../../templates/operations/visit_center.html)
