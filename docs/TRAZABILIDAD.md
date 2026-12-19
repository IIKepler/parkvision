# Trazabilidad del proyecto

## Implementación vigente 012 + 011 · 09-11-2026

Autorización del alcance conjunto: «Si». [Resultados y límites](../specs/012-monitoreo-mosaico/validation.md). Las tablas de propuesta posteriores se conservan como historia, sin renumerar HU/RF/RNF ni cambiar COBIT.

| Requisito | Tareas | Código final | Comprobación |
|---|---|---|---|
| RF-012-01/02/07, RNF-012-01 | T-012-03/07 | views.monitoring, monitor_grid/monitor_tile, monitor_grid.css/js | 4 fichas, paginación, detalle/Escape, ambos temas, medidas DOM y móvil en check_monitor_grid_ui |
| RF-012-03/04, RNF-012-02 | T-012-04/07 | parking_views.control ensure, parking.js | PostgreSQL: dos clientes concurrentes reutilizan; manual/finalizado/zonas incompatibles no reemplazados; UI play/pausa/manual |
| RF-012-05 | T-012-05/07 | visit_views, visit_center, base, redirección monitoring | test_visit_workspace adaptado y check_visit_workspace_ui: registro, plazo, revisión, salida y enlaces |
| RF-012-08/09/10/11, RNF-012-04 | T-012-11/12/13/14 | monitor_metrics, dashboard_metrics, monitor_metrics.js, HUD | counts/cobertura/desconocido, snapshots, fuentes habilitadas, GET sin mutación, payload por rol; UI guard/admin |
| RF-012-06, RF-011-01/02/03/04, RNF-011-02/04 | T-012-06/14, T-011-03/05 | live_views, modelos Live*, rutas /monitoreo/vivo, live_monitor.html/js | auth/CSRF/roles, endpoint literal privado, geometría y prueba de imagen firmada, frescura/secuencia; UI sintética |
| RF-011-05/06/07/08, RNF-011-01/03 | T-011-04/06/07 | live_state, live_worker, live_transport, monitor_live_camera, analyze_videos/runlocal, notifications | 2/3 s, hueco/estancia/aviso único, reconocimiento sin salida, cola MJPEG acotada, no redirects, exclusión/prioridad GPU; smoke con pesos locales |
| RNF-012-02, RNF-011-03 | T-012-08, T-011-03/08 | migraciones 0013/0014, verify_monitor_migration | Restauración nueva y SHA-256 iguales: 27 tablas/8.694 filas previas; operativo migrado sin reinicializar |
| RNF-012-03, RF-012-06, RF/RNF-011 | T-012-09, T-011-02/07 | Guía MONITOREO_MOSAICO_VIVO | Android/red/maqueta/rendimiento sostenido pendientes; no confundir fixture con piloto |
| Todos | T-012-01/02/10 | specs/planes/tareas/validación, DECISIONES D-024, ESTADO, manual | Línea base 172 → regresión 194; aceptación del usuario pendiente |

Sustituciones autorizadas: RF-007-10/11 (inicio al reproducir y detalle), RF-010-01/05 (ubicación de Visitas), limitadas a esa presentación/activación; historial y contratos previos conservados.

## Monitoreo en mosaico 012 · propuesta 09-11-2026

| Requisito | Tareas propuestas | Integración prevista | Evidencia actual |
|---|---|---|---|
| RF-012-01/02/07, RNF-012-01/03 | T-012-03/07 | views.monitoring, monitoring/parciales, parking.css/js, app.js/analysis.js | Inspección: una fuente por página, controles DOM obligatorios; UI de mosaico no implementada |
| RF-012-03/04, RNF-012-02 | T-012-04/07 | parking_views.control y parking.js; operación ensure aditiva propuesta | Aclaración del usuario; create existente no es idempotente; pruebas pendientes |
| RF-012-05 | T-012-05/07 | visit_views, visits y parciales, base, enlaces heredados | Visitas actuales integradas; traslado no implementado |
| RF-012-06 y RF/RNF-011 | T-012-06/08/09 | Plan 011 reutilizado: modelos aditivos, captura/worker, vistas/UI, avisos | Sin cámara real ni migración nueva; pruebas sintéticas/físicas pendientes |
| RF-012-08/09 | T-012-12/14/07 | HUD existente, monitoring/dashboard y CSS/JS locales | Solicitud de métricas/colores; no se copiaron valores de las imágenes ni se implementó aún |
| RF-012-10/11, RNF-012-04 | T-012-11/13/14/07 | Agregador de lectura propuesto, views.dashboard, respuestas por rol y gráfico por cámara | Inspección de snapshots y feed POST; fórmulas y denominadores documentados, pruebas pendientes |
| Todos | T-012-01/02/10 | Spec, plan, validación y documentación | Documentación preparada; pip check/manage.py check de revisión inicial aprobados, no validación del incremento |

[Spec 012](../specs/012-monitoreo-mosaico/spec.md) registra sustituciones propuestas de RF-007-10/11 y RF-010-01/05, conservando IDs e historia. [Plan](../specs/012-monitoreo-mosaico/plan.md), [tareas](../specs/012-monitoreo-mosaico/tasks.md), [matriz de validación](../specs/012-monitoreo-mosaico/validation.md). No hay cambios de código aprobados por esta tabla ni aceptación inferida.

## Cámara en vivo 011 · propuesta 27-10-2026

| Requisito | Tareas propuestas | Código previsto, aún inexistente | Evidencia |
|---|---|---|---|
| RF-011-01/02/03/04, RNF-011-02/04 | T-011-02/03/05 | modelos aditivos, live_forms/live_views, rutas y UI local | Solo inspección y documentación T-011-01 |
| RF-011-05/06/08, RNF-011-01/03 | T-011-04 | live_capture/live_monitor, comando separado, coordinación runlocal/analyze_videos | Pruebas de reloj, captura y PostgreSQL pendientes |
| RF-011-07 | T-011-06 | LiveExpiry y avisos internos con origen en vivo | Deduplicación/revisión y cortes pendientes |
| Todos | T-011-07/08 | tests y manuales previstos | [Matriz y límites](../specs/011-camara-en-vivo/validation.md); sin dispositivo ni aceptación |

[Spec](../specs/011-camara-en-vivo/spec.md), [plan](../specs/011-camara-en-vivo/plan.md), [tareas](../specs/011-camara-en-vivo/tasks.md). Implementación espera cierre del cuadro y continuar sobre alcance presentado. Las referencias previstas no son archivos implementados ni pruebas aprobadas.

## Visitas simplificadas 010 · 21-10-2026

| Requisito | Tarea | Código | Evidencia |
|---|---|---|---|
| RF-010-01/02/03/05 | T-010-02 | visit_views, monitoring/base, visit_hub/workspace/register_panel/detail_panel y páginas heredadas; visits.css y visits.js | test_visit_workspace; check_visit_workspace_ui |
| RF-010-04, RNF-010-01/02 | T-010-01/03 | monitor_context GET sin escrituras, relojes separados, POST existentes, diálogo nativo y fallback | [Validación 010](../specs/010-visitas-simplificadas/validation.md) |

## Incremento 007 · monitoreo de estacionamientos

Solicitud directa del 17-10-2026 y dirección visual posterior autorizan implementación. [Spec](../specs/007-monitoreo-estacionamientos/spec.md), [validación](../specs/007-monitoreo-estacionamientos/validation.md).

| Requisito | Tarea | Implementación | Evidencia actual |
|---|---|---|---|
| RF-007-01 | T-007-01/02 | ParkingZone, ZoneForm, 0012, Zonas | 41 contornos operativos editables; cero visitas inferidas |
| RF-007-02/03 | T-007-02 | parking.build_timeline/transition, ParkingPlayback | test_parking: debounce, huecos, polígono, salida tras vencimiento |
| RF-007-04 | T-007-02 | parking.advance, parking_views, parking.js | 120 s × 60, pausa/búsqueda/recarga, versiones y bucle |
| RF-007-05 | T-007-02 | ParkingExpiry, notifications, parking_alerts | Alerta única, feed global y reconocimiento persistido |
| RNF-007-01 | T-007-02/04 | API, locks, snapshots, zone_delete | CSRF/permisos, zona oculta, borrado aislado; respaldo restaurado y 13 tablas conservadas |
| RF-007-06 | T-007-03/04 | parking.css, base, monitoring, filtros | Edge 155: 1440/390/320, temas, sin errores JS/overflow |


## Incremento 006: entradas y visitas

14 de octubre de 2026: implementación autorizada; verificación sintética, no aceptación de campo. [Plan](../specs/006-entradas-visitas-mp4/plan.md) y [validación](../specs/006-entradas-visitas-mp4/validation.md) distinguen QA y activación operativa.

| Requisito | Tareas | Código | Evidencia |
|---|---|---|---|
| RF-006-01 | T-006-02 | models, zone_forms, zones y migración 0011 | Casilla en Edge; defaults/migración en test_visits |
| RF-006-02 | T-006-03 | vision, zones_engine, EntryEvent | ByteTrack real con cajas controladas, transición, personas, huecos y polígono |
| RF-006-03 | T-006-04 | visits.VisitForm, visit_views, visit_register | Duraciones, permisos, confirmación, duplicados y referencia visual |
| RF-006-04 | T-006-04 | SimulationSession, visits.move_clock, visits.js | Frontera exacta, pausa, fin, comandos viejos, dos pestañas y snapshots |
| RF-006-05 | T-006-05 | VisitAlert, notifications, reports | Aviso fuera de Monitoreo, sin sonido, reconocimiento distinto de salida, PDF |
| RNF-006-01 | T-006-02/05/06 | Constraints, transacciones, zone_views, video | CSRF, historial, aislamiento, rollback y suite de regresión |

Pruebas: `operations/tests/test_visits.py`, `scripts/check_visits_ui.py` y suites previas. No hay evidencia de precisión real o piloto.

## RF-003-09: eliminación confirmada

T-003-10 a T-003-12 completadas el 14 de octubre de 2026; elección explícita de borrado permanente con confirmación. Código: `config/urls.py`, `operations/zone_views.py`, auditoría en `models.py`/`0010_zone_deleted_audit.py`, `templates/operations/zones.html` y `zone_delete.html`. Seis casos `ZoneDeleteTests` en `test_zone_delete.py` verifican confirmación, permisos/CSRF, aislamiento, PDF, rollback y worker intercalado; `check_video_ui.py` prueba el recorrido y presentación en móvil/escritorio. 115 ejecuciones antes, 121 después y UI completa aprobada. [Evidencia y archivos](../specs/003-zonas-avisos-reportes/validation.md). Excepción autorizada a conservación RF-003-06; otras zonas/fuentes y auditoría se conservan. Sin borrados operativos de prueba ni recuperación integral ensayada.

## Matriz por requisito

Añadida el 10 de octubre de 2026 sobre la base `089a4d6`. Los IDs se introducen ahora sin renumerar los incrementos históricos. Las tareas documentadas de 001-003 son de reconstrucción; T-002-06 recibió autorización posterior y se completó con ejecución UI del 10. **EH**: verificación histórica, UI del 8 de octubre y backend del 9 (84 pruebas globales); **I**: inspección actual; **P**: propuesto; **E10**: ejecución del 10 tras T-002-06. EH no significa ejecución hoy ni aceptación del usuario. La suite completa fue repetida el 10; detalle, resultados y límites en VALIDACION y en el `validation.md` de cada spec.

| Requisito | Tarea documental o futura | Código real / propuesta | Prueba concreta o evidencia | Estado / límite |
|---|---|---|---|---|
| RF-001-01 | T-001-01, T-001-03 | `accounts/views.py` | `test_login_throttles_and_recovers`, `test_logout_requires_post_and_records` | EH; no auditoría integral |
| RF-001-02 | T-001-01, T-001-03 | `accounts/services.py`, `accounts/permissions.py` | `test_guard_cannot_read_or_mutate_administration_even_with_superuser_flags` | EH; rol comprobado en servidor |
| RF-001-03 | T-001-01, T-001-03 | `operations/views.py`, `operations/models.py` | `test_installation_changes_are_persistent_audited_and_timezone_active`, `test_guard_history_is_scoped_and_has_date_action_filters` | EH; no inviolabilidad frente a DBA |
| RF-001-04 | T-001-02, T-001-03 | `templates/accounts/login.html`, `static/js/app.js` | `test_accessible_login_preserves_form_contract`, `scripts/check_video_ui.py` | EH; usuarios mayores pendientes |
| RF-001-05 | T-001-02, T-001-03 | `static/js/theme.js` | `scripts/check_theme_ui.py` | EH; depende del reloj del equipo |
| RNF-001-01 | T-001-01, T-001-03 | `config/settings.py`, `operations/middleware.py` | `test_csrf_is_required_for_login_logout_and_mutations`, `test_security_headers_and_authenticated_health` | EH parcial; no certificación |
| RF-002-01 | T-002-01, T-002-04 | `operations/video.py` | `test_multiple_uploads_persist_files_and_audit`, `test_invalid_extension_header_empty_and_size_are_rejected` | EH; no todos los códecs |
| RF-002-02 | T-002-01, T-002-04 | `operations/video.py`, `static/js/app.js` | `test_stream_ranges_full_head_and_invalid_requests`, `scripts/check_video_ui.py` | EH; fuentes MP4 |
| RF-002-03 | T-002-02, T-002-04 | `operations/analysis.py`, `operations/models.py` | `test_completed_video_can_be_reanalyzed_after_worker_returns`, `test_worker_presence_and_cancel_prevents_late_writes` | EH; no capacidad de producción medida |
| RF-002-04 | T-002-02, T-002-04 | `operations/vision.py`, `static/js/analysis.js` | `test_decoder_timestamps_and_empty_detections_are_persisted`, suite UI | EH con fixtures; no precisión |
| RF-002-05 | T-002-03, T-002-04 | `operations/management/commands/runlocal.py` | `test_starts_both_and_stops_only_owned_processes`, `test_reuses_existing_worker_without_stopping_it` | EH; no SLA |
| RF-002-06 | T-002-05, T-002-04, T-002-06 | `operations/video.py`, `templates/operations/camera_delete.html`, `scripts/check_video_ui.py` | `test_confirmed_delete_removes_related_data_and_preserves_other_camera`, `test_delete_failure_rolls_back_related_data_and_keeps_file`; suite UI de confirmación/cancelación | EH + E10; T-002-06 verificada con MP4 sintéticos, sin datos operativos |
| RNF-002-01 | T-002-02, T-002-04 | `operations/vision.py`, `scripts/prepare_vision.py` | Inspección y ejecución MP4 histórica en VALIDACION | I + historia; no auditoría de red completa |
| RF-003-01 | T-003-01, T-003-04 | `operations/zone_forms.py`, `operations/zone_views.py` | `test_geometry_validation`, `test_edit_snapshots_old_configuration_and_queues_new_revision` | EH; sin calibración de campo |
| RF-003-02 | T-003-01, T-003-04 | `operations/zones_engine.py` | `test_missing_or_empty_samples_break_presence`, `test_empty_detection_never_means_free` | EH; no ocupación física |
| RF-003-03 | T-003-01, T-003-04 | `operations/zones_engine.py`, `operations/models.py` | `test_person_after_five_seconds_and_vehicle_isolation`, `test_vehicle_authorization_is_not_invented` | EH parcial; caso dedicado de vehículo exactamente 30 s no identificado |
| RF-003-04 | T-003-02, T-003-04 | `operations/notifications.py` | `test_stall_threshold_dedup_recovery_and_failure_sound` | EH; requiere consulta desde sesión abierta |
| RF-003-05 | T-003-02, T-003-04 | `static/js/notifications.js`, `templates/partials/notifications.html` | `test_overlay_controls_are_available_to_guard`, `scripts/check_video_ui.py` | EH; sonido físico no medido |
| RF-003-06 | T-003-03, T-003-04 | `operations/zone_views.py`, `operations/notifications.py`, `operations/video.py` | `test_review_is_audited_and_cannot_overwrite`, `test_video_with_processing_alert_preserves_history` | EH; conservación salvo eliminación confirmada RF-002-06 |
| RF-003-07 | T-003-03, T-003-04 | `operations/reports.py` | `test_pdf_pagination_long_text_and_markup_escape`, `test_invalid_report_filter_is_not_silently_ignored` | EH y render histórico; no reporte de piloto |
| RNF-003-01 | T-003-03, T-003-04 | `operations/zone_views.py`, `operations/notifications.py` | `test_permissions_csrf_and_source_visibility`, `test_permissions_csrf_and_no_alerts_on_idle` | EH parcial; no auditoría integral |
| RF-004-01 | T-004-01; futura T-004-03 | `scripts/train_vision.py` | `test_valid_dataset_and_fingerprint`, `test_duplicates_across_splits_and_downloads_rejected` | EH sintética; dataset real pendiente |
| RF-004-02 | T-004-01; futuras T-004-04, T-004-05 | CLI existente `scripts/train_vision.py` | Inspección de train/validate; no entrenamiento completo | I; aceptación end-to-end pendiente |
| RF-004-03 | T-004-02, T-004-03, T-004-04, T-004-06 | Protocolo propuesto, sin nuevo código | Ninguna métrica medida; validación futura definida en spec | P; no autorización de experimentos |
| RF-004-04 | T-004-01; futura T-004-07 | Procedimiento `docs/ENTRENAMIENTO.md` | Sin ensayo de activación/recuperación de candidato | I documental; ejecución pendiente |
| RNF-004-01 | T-004-01, T-004-02, T-004-05 | `scripts/train_vision.py`, `.gitignore` | Inspección y test de rechazo de descargas; recursos pendientes | I + EH parcial; no prueba de carga |

Rutas de las definiciones y evidencias completas: [001](../specs/001-acceso-y-tema/validation.md), [002](../specs/002-videos-y-analisis/validation.md), [003](../specs/003-zonas-avisos-reportes/validation.md), [004](../specs/004-entrenamiento-y-evaluacion/validation.md). Cada carpeta enlaza spec, plan y tareas. No sumar asociaciones como porcentaje de cobertura; una prueba puede respaldar varios requisitos.

## Diseño integrado del 11 de octubre

| Requisito | Tareas | Código y evidencia | Límite |
|---|---|---|---|
| RF-005-01 | T-005-01, T-005-02, T-005-03 | `partials/account.html`, `app.js`, `workspace.css`; UI teclado/cierre/foco/sin desplazamiento | Edge con Popover nativo |
| RF-005-02 | T-005-01, T-005-02, T-005-03 | Parcial por rol; `AccountInterfaceTests` y UI de rutas/admin/guardia/logout | Ocultar enlaces no sustituye permisos; servidor comprobado |
| RF-005-03 | T-005-01, T-005-02, T-005-03 | Base/login/dashboard/CSS; capturas reales claro/oscuro escritorio/móvil | Sin validación con usuarios mayores |
| RNF-005-01 | T-005-01, T-005-02, T-005-03 | 84 pruebas antes, 87 después; suites UI y horario; iconos locales ISC | No cambios de datos, esquema, API, modelos ni precisión medida |

Estado, archivos y controles de maqueta e integración: [validación 005](../specs/005-diseno-espacio-personal/validation.md).

Ajuste T-005-04 (RF-005-02, RF-005-03, RNF-005-01): control de tema movido de `partials/account.html` a `.topbar-place` en `base.html`. `AccountInterfaceTests` y `check_video_ui.py` comprueban ubicación, teclado, roles y persistencia; resto del menú y horario conservados. Verificado el 11 de octubre; decisión D-013.

## Relación con los objetivos de alcance

RF-003-08, implementada el 13 de octubre: T-003-05 a T-003-09 completadas. `zone_geometry.py`, modelos/formularios/vistas/motor, `zones.js`, plantilla/CSS de editor, evidencia y PDF; migración aditiva 0009. `test_polygon_zones.py` verifica topología, centro/borde, snapshots, permisos/PDF y migración de registros antiguos; `check_video_ui.py` verifica dibujo, ajuste, tacto/bandas negras, persistencia y revisión histórica. 87 pruebas antes y 115 ejecuciones después (9 pruebas nuevas más 19 regresiones heredadas repetidas); UI/PDF revisados. [Evidencia](../specs/003-zonas-avisos-reportes/validation.md); no mide precisión YOLO.

T-005-05 (RF-005-01, RF-005-02): Perfil sustituye Mi espacio solo en textos de `base.html` y `partials/account.html`, con etiquetas accesibles coherentes. `AccountInterfaceTests` comprueba textos nuevos y ausencia del anterior; `check_video_ui.py` comprueba nombres accesibles. Decisión D-014; evidencia en validación 005.

| Objetivo de ALCANCE | Specs relacionadas | Exclusión que se conserva |
|---|---|---|
| Acceso, roles y administración | 001 | Sin nuevos roles ni registro público |
| Registro ordenado y trazabilidad | 001, 002, 003 | Sin garantías forenses no medidas |
| Cámaras y detección | 002, 003, 004 | MP4 no equivale a cámara en vivo ni ocupación |
| Historial y reportes | 003 | PDF por análisis, no estadísticas de piloto |
| Preparar etapas futuras | 004 y ROADMAP | Propuesta no autoriza implementación |

## Registro histórico por incrementos

Se conserva a continuación el historial anterior a la adopción SDD. Sus fechas y estados describen cada entrega; para el estado consolidado usar [ESTADO_PROYECTO](ESTADO_PROYECTO.md) y la matriz anterior.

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
| Zonas sin sitio piloto | `ParkingZone`, editor rectangular/poligonal sobre MP4 y revisiones | `test_zones.py`, `test_polygon_zones.py`, canvas y formulario en Edge |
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


| RF-007-07/08/09 | T-007-05 | parking.js, analysis.js, monitoring y analysis_controls | Edge: solo stroke verde/rojo; desconocido transparente; navegación automática=0, resize de canvas=0, controles estables; 15 pruebas PostgreSQL |

## Propuesta 008 · 20-10-2026

RF-008-01 a RF-008-04 y RNF-008-01/02: [spec](../specs/008-vista-cenital-alertas/spec.md), tareas T-008-01 a T-008-04 en [tasks](../specs/008-vista-cenital-alertas/tasks.md). Código y pruebas pendientes; inspección documental en [validation](../specs/008-vista-cenital-alertas/validation.md). No autoriza implementación.

### Implementación autorizada 008

T-008-01 → snapshots ZoneEvaluation/ParkingPlayback y contrato en spec 008; T-008-02 → operations/alert_evidence.py; T-008-03 → zone_views.py, parking_views.py, notifications.py, rutas, plantillas alert_scene/parking_evidence, JS/CSS locales; T-008-04 → operations/tests/test_alert_evidence.py y scripts/check_alert_evidence_ui.py. RF-008-01/04 historial, RF-008-02 estados, RF-008-03 símbolos sin cubiertas/interiores no inferidos, RNF-008-01 permisos/localidad, RNF-008-02 descripción y móvil. Ver validation 008 para ejecución y límites; no equivale a aceptación del usuario.

T-007-06 → RF-007-10/11: templates/operations/monitoring.html, static/js/parking.js, static/css/parking.css; scripts/check_parking_ui.py y validación 007 del 20-10-2026. Reproducción sin sesión, inicio simple y opciones de prueba cerradas; 21 regresiones PostgreSQL y Edge aprobadas.

T-007-07 → RF-007-12/13: ZoneForm/VisitorLimitForm, zone_views.visitor_limit y zone_list, ruta zone_visitor_limit, plantillas de zonas/límite; test_zone_duration (5) y flujo Edge de guardia. 67 pruebas PostgreSQL; historial de validación 007 del 20-10-2026.

RF-003-10 → T-003-13: zone_views.delete_locked_zone/zone_bulk_delete, ruta zone_bulk_delete, templates zones/zone_bulk_delete, zones.js y parking.css; test_zone_bulk_delete y runner check_parking_ui. 32 pruebas PostgreSQL y Edge, evidencia en validación 003 del 20-10-2026.

## Rediseño transversal 009 · 20-10-2026

| Requisito | Tarea | Implementación | Evidencia |
|---|---|---|---|
| RF-009-01, RF-009-02 | T-009-01, T-009-02 | `static/css/identity.css`, inclusión en `templates/base.html` | [Validación 009](../specs/009-estilo-petroleo-verde/validation.md) |
| RNF-009-01, RNF-009-02 | T-009-03 | Sin cambios backend; temas, foco y estados conservados | [Validación 009](../specs/009-estilo-petroleo-verde/validation.md) |

T-013-09 → presentación 013: static/css/modern.css y templates/base.html; check_identity_ui.py, 192 comprobaciones aprobadas el 15-11-2026. Evidencia en specs/013-operacion-vivo/validation.md.

T-013-10 → RF-013-01: templates/base.html, operations/monitor_grid.html, live_monitor.html y visit_center.html; test_visit_workspace (5) y check_visit_workspace_ui (26 capturas) aprobados 15-11-2026.

T-013-11 → revisión de avisos 013: notification_reviews.py, notification_history*.html, notifications.py/js y notifications.html, modern.css, config/urls.py. Pruebas test_notification_reviews y test_notifications: 12 aprobadas. check_notification_review_ui: seis capturas, descarte/corrección y borrador estable aprobados. Evidencia en validación 013.

RF-013-06 → T-013-06: retiro de cinco fuentes y archivos operativos mediante camera_delete, respaldo/restauración/fingerprint y conteos cero. Registro privado runtime/backups/retiro_mp4_20261115_081733/report.json. RF-013-02: acceso en vivo desde Monitoreo sin MP4, guía IP Webcam y prueba de imagen existente. 36 pruebas aprobadas, celular real pendiente.

T-013-12 → corrección de cámara 011/013: live_worker.clear_cache/publish, live_views.frame/control y live_monitor.js/html. test_monitor_increment ampliado; 38 pruebas PostgreSQL y check_monitor_grid_ui con 23 capturas y continuidad 362 muestras/13 frames/cero blancos. Cámara física pendiente de endpoint accesible. Validación 013.

T-013-13 → fluidez solicitada: static/js/live_monitor.js (100 ms, pausa en segundo plano), scripts/check_monitor_grid_ui.py (mínimo 24 imágenes en prueba de seis segundos). Resultado 55 imágenes, 362 muestras y cero blancos. Validación 013.

T-013-14 → fluidez de análisis activo: live_worker.publish_preview/run, live_state.preview_payload, live_views.preview_frame, live_transport.capture con secuencia inicial y live_monitor.js/html. Recarga conservadora monitor_live_camera --resume. test_monitor_increment ampliado: 41 pruebas combinadas aprobadas. check_monitor_grid_ui: 23 capturas, analyzed_video_continuity 56 imágenes/6 s y cero blancos. Validación 013.

RF-013-10 → T-013-16: dashboard_metrics.html, dashboard.css, monitor_metrics.js; API monitor_metrics.summary reutilizada. 36 pruebas PostgreSQL y check_dashboard_ui con 16 capturas, roles, temas, tamaños, foco, desconocidos y errores. Evidencia en validación 013.

| RF-013-11 | T-013-17 | OperationalVisit/Expiry; operational_visits y vistas; plantilla/CSS/JS de visitas; notifications/reviews/metrics/live_worker; migración 0015 | test_operational_visits (11), regresión combinada (71), Edge 12 capturas/privacidad offline; respaldo restaurado 33 tablas/536 filas | Implementado/verificado; aceptación visual del usuario pendiente |

| RF-013-12 | T-013-18 | dashboard_metrics.html, monitor_metrics.js, dashboard.css; API visits_open conservada | test_operational_visits: conteo/privacidad; check_dashboard_ui.py: roles/temas/responsivo | Implementado/verificado: 48 pruebas + 16 capturas; aceptación del usuario pendiente |

| RF-013-13 | T-013-19 | LiveMapPlacement/0016, live_map, plantilla/SVG/JS, live_monitor, navegación/zone_views | 7 pruebas nuevas; combinaciones 55 y 65 aprobadas; Edge 16 capturas; respaldo restaurado 35 tablas/551 filas | Implementado/verificado; aceptación visual pendiente |

| RF-013-15 | T-013-21 | templates/partials/notifications.html, static/js/notifications.js, templates/base.html | 25 pruebas existentes PostgreSQL aprobadas; Edge sintético de textos, fecha, controles y navegación; evidencia privada runtime/ui/alert-copy/ | Implementado/verificado; aceptación visual pendiente |

| RF-013-16 | T-013-22 | LiveMapPlacement/0017, live_map, vista/plantilla Plazas, editor JS/CSS, configuración en Monitoreo; verificador de migración con columnas previas | 40 pruebas PostgreSQL; check_spatial_editor_ui.py con persistencia y 12 capturas; respaldo restaurado/comparado 36 tablas/591 filas | Implementado/verificado; aceptación visual pendiente |

| RF-013-17 | T-013-23 | LiveMapPlacement.vertices/0018; live_map.validate_vertices/estado/guardado; live_map.js/CSS y plantilla del plano | 42 pruebas PostgreSQL; Edge con cuatro tiradores independientes/teclado/recarga, 12 capturas; respaldo restaurado/comparado 36 tablas/595 filas | Implementado/verificado; web recargada, aceptación visual pendiente |

| RF-013-18 | T-013-24 | templates/operations/live_map.html: geometría en campos internos ocultos; QA adaptado a fixture girado | check_spatial_editor_ui.py: panel oculto y recorrido de edición/guardado real, 12 capturas; HTTP 200 local | Implementado/verificado; aceptación visual pendiente |

| RF-013-19 | T-013-25 | live_worker.run, live_views.state bundle opcional; live_monitor.js/html sin conmutador | 44 pruebas PostgreSQL; scheduler controlado, bundle privado, check_live_fluency_ui.py con 47 fotogramas/6,009 s sintéticos y 12 capturas; web/worker recargados | Implementado/verificado sintéticamente; FPS físicos y aceptación pendientes |

| RF-013-20 | T-013-26 | MonitorCamera, migración 0019, monitor_channels, MonitorCaptures y live_monitor.html | test_monitor_channels.py y scripts/check_three_camera_ui.py, tres MJPEG sintéticos en PostgreSQL/Edge | Verificado en escritorio y móvil simulado. Prueba física pendiente |

| RF-013-21 | T-013-27 | live_views.monitor, plantilla live_monitor, MonitorCamera y migración 0020 | test_monitor_channels y check_three_camera_ui | Alta individual, límite de cuatro, recarga y disposición adaptable |

| RF-013-22 | T-013-28 | SharedInference y MonitorCaptures, monitor_channels y tarjetas del mosaico | test_live_schedule, test_monitor_channels y check_three_camera_ui con PostgreSQL/Edge | Siete pruebas focalizadas aprobadas; cuatro fuentes de prueba, rendimiento físico pendiente |

| RF-013-23 | T-013-29 | inference_service, operations.remote_inference, live_transport y live_worker | Comparación CPU, test_runlocal y recorrido con la API en check_three_camera_ui | 248 detecciones coincidentes en 128 imágenes y recuperación con cuatro señales de prueba. [Evidencia](../specs/013-operacion-vivo/validation.md) |

RF-013-24 / T-013-30 · 15-12-2026. Mosaico con HTTP privado por cámara en tramos de 12 s, pausa en segundo plano y respaldo individual. Se conservan las rutas JPEG y JSON y el supervisor de inferencia. Código en operations/live_stream.py, live_views.py, monitor_channels.py y static/js/live_stream.js, live_monitor.js y monitor_channels.js. Pruebas en operations/tests/test_live_stream.py y scripts/check_three_camera_ui.py.

RF-013-25 / T-013-31 · Inicio de administración. Máximo de vehículos por vista vigente en operations/live_state.py y monitor_channels.py. Presentación en static/js/monitor_metrics.js. Pruebas en test_monitor_channels.py y scripts/check_dashboard_ui.py.

RF-013-26 / T-013-32 · Inferencia en una pestaña. operations/browser_inference.py, operations/detector.mjs, operations/live_worker.py y static/js/browser_engine.js. Verificación en operations/tests/test_browser_inference.py y scripts/check_browser_inference.py. Guía en [YOLO en el navegador](YOLO_NAVEGADOR.md).

RF-013-27 / T-013-33 · Reutilización de JPEG en el mosaico. `operations/browser_inference.py`, `operations/live_views.py`, `operations/monitor_channels.py` y los clientes de Monitoreo. [Pruebas](../specs/013-operacion-vivo/validation.md).

RF-013-28 / T-013-34 · Casilla Vertical. Migración `0021_camera_vertical`, captura en `operations/live_transport.py` y formulario de Monitoreo. [Pruebas](../specs/013-operacion-vivo/validation.md).

RF-013-29 / T-013-35 · Video independiente de YOLO en Monitoreo. Selección y observación en `operations/live_views.py` y `operations/monitor_channels.py`. Presentación en `static/js/live_monitor.js` y `static/js/monitor_channels.js`. [Pruebas](../specs/013-operacion-vivo/validation.md).

RF-013-30 / T-013-36 · Estado de cámaras y caducidad en Inicio. `operations/live_state.py`, `operations/monitor_channels.py` y `static/js/monitor_metrics.js`. Las pruebas de roles y transiciones están en [la validación de operación en vivo](../specs/013-operacion-vivo/validation.md).

RF-013-31 / T-013-37 · Plano numerado de la maqueta. Geometría y asociación por código en `operations/maqueta_map.py`, vista en `templates/operations/maqueta_map.svg.html`, estados en `operations/live_map.py` y pruebas en `operations/tests/test_live_map.py` y `scripts/check_maqueta_ui.py`. [Validación](../specs/013-operacion-vivo/validation.md).
