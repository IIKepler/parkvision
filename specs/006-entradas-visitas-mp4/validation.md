# Validación 006

14 de octubre de 2026: implementación autorizada con «Si» y «Sigue». El usuario autorizó posteriormente «Sí, respaldar, aplicar y reiniciar». Se preservaron cambios pendientes anteriores, datos y pesos. Esta evidencia no equivale a aceptación funcional del usuario ni validación en terreno.

## Backend y dependencias

- `manage.py test accounts operations --noinput`: **121 pruebas base** aprobadas (18,997 s), **135 finales** aprobadas (20,913 s), PostgreSQL aislado `test_parkvision_qa_visits_20261014`. No SQLite. Las excepciones impresas de muestras vacías/MP4 inválido son casos negativos esperados.
- `operations/tests/test_visits.py`: 14 casos nuevos. Personas/vehículos simultáneos, transición e inicio dentro, huecos y polígono frente a envolvente; análisis antiguos; minutos/horas, valores inválidos, eventos futuros, duplicados y registro tardío; frontera exacta/superada, aviso único sin sonido, reconocimiento distinto de salida y cierre previo sin vencimiento; pausa, comando viejo, avance solo hacia delante, archivo terminado y sesión nueva; permisos/CSRF, fuentes/zonas ocultas, reanálisis y revisiones aisladas; PDF, borrado confirmado y rollback; migración aditiva desde 0010.
- ByteTrack real de Ultralytics **8.4.157** ejecutado con cajas controladas de `Boxes`, asociación estable y reinicio entre videos. No inferencia real en estos tests. `lap==0.5.13` instalado explícitamente sin actualizar otros paquetes, fijado en requirements-vision y licencia documentada.
- `makemigrations --check --dry-run`: sin cambios. `pip check`: sin dependencias rotas. Ruff sobre `accounts operations config scripts manage.py` y `git diff --check` correctos. `ruff check .` detectó 15 incidencias preexistentes en scripts auxiliares `.archify`; no se modificaron.
- `scripts/check_repository.py` no terminó: intenta leer como archivo el directorio previo `.archify/architecture-parkvision-20261009-115354/evidence-repo` y obtiene PermissionError. No se afirma escaneo de secretos completo ni se modifica ese material ajeno. Respaldo y evidencias de este incremento permanecen excluidos de Git.

## Navegador y PDF

- `scripts/check_visits_ui.py`: **Edge 155.0.4283.45**, MP4 generado y detecciones controladas, PostgreSQL/servidor/media temporales. Casilla Entrada creada por administrador, acceso de guardia, persona/vehículo, registro manual de 0,1 minutos, dos pestañas con reloj compartido, vencimiento visible desde Inicio, revisión sin salida automática y salida manual. Exportación PDF con usuario y aviso.
- Claro/oscuro, 1440/390/320 px; capturas de sesión, formulario y aviso inspeccionadas. Verificación de ancho real de viewport y límites de controles/encabezados; caja de evidencia no vacía mediante lectura de píxeles del canvas, video privado en instante del paso. Ajuste de mínimos de grid para evitar recortes móviles. No se certifica accesibilidad con usuarios mayores.
- `scripts/check_video_ui.py`: suite anterior completa aprobada tras corregir carrera de botones de análisis. Conserva login/roles, Perfil, tema automático, reproducción/reanálisis/cancelación, polígonos, avisos/sonidos, revisión, retiro confirmado de zona/cámara y PDF. Cero errores JavaScript en ambas suites.
- `runtime/ui/visits-report.pdf` extraído con pypdf, renderizado con Poppler e inspeccionado: ingreso/límite/salida, responsable, revisión y motivo del aviso, advertencias de simulación; sin recortes observados. Poppler emitió advertencias sobre fuentes de sustitución Symbol/ArialUnicode, sin defectos visibles en esta página.
- Evidencias privadas excluidas de Git: `runtime/ui/visits-results.json`, `video-results.json`, `visits-*.png`, PDF y logs. Los recuadros del MP4 QA son fixtures, no una medición de precisión del detector.

## Incidencias encontradas y resueltas

1. Prueba inicial comparaba texto Unicode sobre JSON escapado: corregida para inspeccionar JSON decodificado.
2. Prueba histórica de migración poligonal consultaba el modelo actual estando la base en 0009: usa ahora modelos históricos del estado de migración, sin alterar la migración previa.
3. Espera nueva de Playwright escrita como expresión infringía CSP: convertida a función; no se debilitó CSP.
4. Regresión general falló dos veces al cancelar inmediatamente después de solicitar análisis: el botón aparecía habilitado mientras `submitting` aún era verdadero, por lo que el clic se ignoraba. Corrección de cinco líneas en `analysis.js`: ambas acciones deshabilitadas hasta finalizar. La prueba final retiene deliberadamente la respuesta GET posterior al registro, comprueba Cancelar deshabilitado, libera la respuesta y exige POST de cancelación y estado visible. Suite completa aprobada también con esta reproducción controlada. No cambió el contrato de la API.
5. Revisión visual detectó una captura durante transición del menú y falta de límites en el formulario nuevo: captura estable y grid acotado, sin reducir tipografía ni modificar el tema global.

## Activación operativa autorizada

Antes de reiniciar: cero análisis/evaluaciones pendientes o activos. Se detuvo únicamente el árbol `runlocal` identificado, sin detener PostgreSQL. Respaldo custom `runtime/backups/before-entry-visits-20261014.dump`, **630770 bytes**, SHA-256 `f9a140443b6b979ca3850c5f6a4615c048d10820273d9a13a9671c19b47078d3`; catálogo validado mediante `pg_restore --list`.

`0011_entry_visits_mp4` aplicada. Comparación de filas y campos anteriores de **10 tablas** antes/después idéntica: usuarios, instalación, fuentes, análisis, fotogramas, zonas, evaluaciones, alertas de presencia/procesamiento y auditoría. Se excluyeron únicamente los campos nuevos de la comparación. Resultado privado en `runtime/ui/visits-migration-result.json`.

Web y procesador reiniciados con `runlocal --port 8000`: login HTTP 200, bloqueo real de worker activo, heartbeat de 1 s y cero migraciones pendientes al comprobar. La continuidad del proceso entre sesiones no está garantizada. No se modificó `.env`, no se reanalizaron MP4 del usuario, no se crearon visitas operativas ni se borraron zonas/alertas. Recuperación documentada en [RECUPERACION](../../docs/RECUPERACION.md); restauración integral del dump no probada.

Comprobación final tras recargar los últimos estáticos: HTTP 200 y HTML referencia el hash nuevo de `analysis.js`; worker con bloqueo real y heartbeat de 0,2 s, sin migraciones pendientes. No hubo commit, push ni despliegue.

## Archivos del incremento

- Datos/visión: `operations/models.py`, `migrations/0011_entry_visits_mp4.py`, `vision.py`, `zones_engine.py`, `requirements-vision.txt`.
- Flujo e integración: nuevos `operations/visits.py`, `visit_views.py`; `zone_forms.py`, `zone_views.py`, `notifications.py`, `reports.py`, `video.py`, `config/urls.py`.
- UI: templates nuevos `visits`, `simulation`, `visit_panels`, `visit_register`, `visit_detail`; menú base, listado de zonas y confirmaciones de eliminación. Nuevos `static/css/visits.css`, `static/js/visits.js`, `visit_evidence.js`; ajuste mínimo de `analysis.js`.
- QA: nuevo `test_visits.py`, nuevo `check_visits_ui.py`; modelo histórico en `test_polygon_zones.py`, regresión de cancelación en `check_video_ui.py`.
- Documentación: spec/plan/tareas/validación 006, índices, README, VISITAS, estado/decisiones/trazabilidad, dependencias, recuperación, operación, arquitectura, alcance y síntesis técnica. El resto del árbol pendiente corresponde a entregas anteriores y se conserva.

## Límites pendientes

No se midió precisión/recall/IDs fragmentados con video anotado real, rendimiento multicámara ni concurrencia de carga. Oclusiones pueden cambiar IDs; un evento no demuestra identidad o dirección física. No se entrenó YOLO, cambiaron pesos ni conectaron cámaras. El reloj lógico puede avanzar sin que el navegador esté mostrando el mismo fotograma; solo Iniciar/Pausar reloj controla plazos, y se limita al final del MP4. El polling no garantiza aviso inmediato durante pérdida de conexión, suspensión o cierre del navegador. Piloto, aceptación del guardia y restauración integral siguen pendientes.
