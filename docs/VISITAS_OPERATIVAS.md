# Visitas operativas · 16-11-2026

## Uso

Abrir Visitas, completar nombre declarado, celular, matrícula y tiempo acordado en minutos u horas, confirmar ingreso y pulsar Registrar ingreso. No hay tiempo prellenado. El rango es de 1 minuto a 7 días; el servidor fija ingreso, vencimiento y autor. No requiere cámara ni zona.

Mientras esté vigente y abierta, el guardia consulta el contacto. Al alcanzar el plazo, esos campos desaparecen de su vista: queda la referencia, el plazo alcanzado y Registrar salida. El aviso anónimo permite Confirmar/Descartar con historial de decisiones. Ninguna revisión equivale a salida. Registrar salida exige confirmación y no borra registros.

Administración dispone de Ver historial en Visitas y conserva nombre declarado, teléfono y matrícula. Son datos declarados manualmente, no identidad ni matrícula verificadas. El historial general solo guarda referencia, autor e instante. No se copian los campos privados a auditoría, URLs ni avisos. Los históricos sin datos se presentan como No registrado cuando corresponda; no se rellenan con identidades inventadas.

## Reloj y conservación

Vencimiento: ahora >= ingreso confirmado + duración registrada. El reloj es del servidor; independiente de MP4, YOLO, zonas o relojes de estancias automáticas. La duración queda como snapshot, sin edición en este incremento. Las sesiones/estancias anteriores mantienen sus límites. No se atribuye presencia continua a una visita manual ni se libera una plaza por vencimiento.

El worker vivo observa vencimientos cada segundo aun con cámara detenida. El POST autenticado de novedades recupera avisos pendientes si el worker falta. Un retraso de procesamiento/red puede retrasar el aviso; el permiso de consulta caduca por hora aunque no exista aún el aviso. No hay SMS real configurado.

Las respuestas son privadas no almacenables. La página no contiene contactos iniciales: los recibe por API autorizada; al vencer elimina el bloque del navegador incluso sin conexión. No usa almacenamiento persistente para contactos. La información que una persona ya vio o copió no puede revocarse fuera de la aplicación.

Los datos permanecen en PostgreSQL tras vencimiento/salida. No se implementó borrado automático ni se fija todavía un plazo definitivo de retención; esa política requiere una decisión posterior. No se borraron ni migraron a reloj vivo Visit, SimulationSession, LiveStay o sus evidencias. Los enlaces históricos explícitos conservan su flujo; la entrada normal /visitas/ usa el nuevo registro.

## Datos, despliegue y recuperación

Migración aditiva 0015_operational_visits: nuevas tablas OperationalVisit y OperationalVisitExpiry; no altera filas de tablas anteriores. Aplicada solo después de dump privado, restauración separada, comparación de contenido, migración de recuperación y nueva comparación. Informe privado: runtime/backups/increment013_visits_20261116_175912/report.json; 33 tablas/536 filas anteriores preservadas. Procesos pausados brevemente y reanudados; cámara detenida, ninguna estancia activa que reiniciar.

Reversión preferente: volver al código anterior conservando las tablas nuevas y los datos. No ejecutar migrate operations 0014 sobre datos nuevos: eliminaría esas tablas. Para recuperación completa, detener procesos, restaurar el dump en otra base y verificarlo; seleccionar esa copia solo después de decidir cómo preservar visitas creadas posteriormente. Nunca restaurar encima de la base actual automáticamente.

## Archivos de este cambio

- operations/models.py y operations/migrations/0015_operational_visits.py: datos aditivos.
- operations/operational_visits.py, operational_visit_views.py y config/urls.py: validación, permisos, reloj y rutas.
- templates/operations/operational_visits.html, static/css/operational_visits.css y static/js/operational_visits.js: registro, temporizador, ocultación y salida.
- operations/notifications.py, notification_reviews.py, monitor_metrics.py y live_worker.py: avisos, revisión y métricas sin datos personales.
- operations/tests/test_operational_visits.py y scripts/check_operational_visits_ui.py: pruebas nuevas; test_monitor_increment.py prepara Installation para independencia tras flush de otras pruebas.
- scripts/verify_monitor_migration.py: etiqueta opcional para respaldos; conserva etiqueta 012 por defecto.
- README, ALCANCE, DECISIONES, ESTADO_PROYECTO, TRAZABILIDAD, VALIDACION, índice specs y documentos de spec 013: reglas, ejecución y límites.

Los cambios previos del dashboard y los demás planes de spec 013 se conservaron. Sin dependencias nuevas, entrenamiento, reconocimiento automático de matrícula, push ni publicación.

## Indicador en Inicio

«Visitas en curso» cuenta registros sin salida confirmada, incluidos los vencidos que requieren atención. Está visible a guardia y administrador sin contactos. Al registrar salida, el siguiente refresco automático actualiza la cifra. Los accesos a Monitoreo, Visitas y Reportes permanecen en el menú lateral; no se repiten como botones en el encabezado de Inicio.
