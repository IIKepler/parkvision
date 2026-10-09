# Acceso accesible y avisos del turno

## Alcance

Acceso simplificado, etiquetas legibles, controles grandes, navegacion por teclado, aviso de mayusculas y temas claro/oscuro. Los controles compartidos conservan las rutas y permisos. No representa una certificacion de accesibilidad ni sustituye pruebas con los guardias que lo utilizaran.

Desde el 8 de octubre el tema sigue la hora local del equipo: claro desde las 09:00 hasta antes de las 21:00, oscuro el resto. Cambia sin recargar y se sincroniza al regresar a la pagina. La eleccion manual dura hasta las siguientes 09:00 o 21:00 y se conserva entre paginas/pestanas si el almacenamiento esta permitido. La preferencia permanente antigua deja de gobernar el tema. Sin almacenamiento, el boton funciona en la pagina actual. Revisar reloj y zona horaria del equipo; la configuracion horaria del recinto para registros no cambia.

Los avisos aparecen en un panel superpuesto, cerrado al entrar, sin reservar una columna ni reducir el contenido. La campana Avisos de la barra superior conserva el contador. Se abre al pulsarla o al llegar una alerta nueva durante la sesion, sin quitar el foco del campo activo. Se cierra con la X, Escape o un clic fuera; cerrar no revisa ni elimina alertas, y el mismo aviso no lo reabre en cada consulta. Se muestran los tres mas recientes y enlaces al historial completo. En movil el panel se adapta al ancho y tiene desplazamiento propio. Requiere navegador actualizado con Popover API (comprobado en Edge).

La consulta autenticada se hace cada cinco segundos mientras la pagina este abierta; navegadores en segundo plano pueden retrasarla. No son notificaciones del sistema operativo ni un servicio de alarma independiente del navegador.

El control Sonido requiere interaccion del usuario para habilitar audio en el navegador. Su preferencia se conserva por usuario en ese navegador; si el navegador bloquea audio, se muestra el estado pendiente. Activarlo emite un tono de prueba. Los avisos nuevos sonoros emiten un tono breve, sin repetirse en cada consulta. Las alertas ya presentes al abrir la pagina se muestran sin reproducir sonidos atrasados. No se guardan motivos ni nombres en el almacenamiento del navegador, solo preferencias e IDs ya anunciados.

## Eventos

| Condicion | Estado y sonido |
|---|---|
| Presencia prolongada anterior | Se conserva la regla existente; aviso visual |
| Vehiculo mas de 30 s en zona con restriccion activa | Visual y tono; siempre **requiere revision** porque no hay registros de autorizacion verificables |
| Persona mas de 5 s en zona con restriccion activa | Visual y tono; no se clasifica como intruso ni se identifica a la persona |
| Analisis solicitado mas de 30 s sin resultados | Visual y tono; en cola desde solicitud o en ejecucion desde ultimo resultado, no desde el heartbeat |
| Fallo de analisis | Visual sin tono; motivo disponible, conservado con fecha, fuente y analisis |
| Visita que supera su tiempo maximo | Pendiente: no existe registro de visitas ni asociacion verificable con vehiculos |
| Camara sin imagenes mas de 15 s | Pendiente de captura en vivo; pausar o finalizar un MP4 no significa desconexion |

No se genera una infraccion de ocupacion no autorizada sin registros que la acrediten. No se implementan robo, accidente, identidad, patentes ni reconocimiento facial.

Las reglas visuales se calculan al terminar el analisis MP4 y la evaluacion de zona. Los segundos son posiciones del video, no horas de una camara en vivo. Restriccion activa es una configuracion de prueba, no una reconstruccion de autorizaciones historicas. El centro de la caja determina pertenencia al rectangulo. Muestras vacias o ausentes interrumpen el intervalo. Vehiculos o personas sucesivos pueden sumar presencia; no existe seguimiento de identidad. Los analisis antiguos no contienen personas: requieren nuevo analisis con un modelo que incluya `person`.

Los fallos del procesador se registran al consultar avisos desde una sesion autenticada. No se garantiza registrar el instante exacto de un fallo ocurrido con todas las paginas cerradas. Se conserva un incidente de cada tipo por analisis; la revision no lo borra. Si llegan resultados despues del aviso, se registra su finalizacion. Se necesita un monitor independiente para alertas operativas con el navegador cerrado.

## Datos y recuperacion

Migracion `0008_accessible_alerts`: agrega reglas y restriccion a zonas, clase evaluada a sus snapshots, clases y ultima entrega a analisis, y tabla `ProcessingAlert`. Las zonas existentes mantienen la regla anterior. No se eliminan registros, archivos, pesos ni migraciones previas.

Antes de aplicarla, hacer `pg_dump` de la base operativa en `runtime/backups/`. Para recuperar el estado anterior, restaurar ese respaldo en **otra base**, con el codigo anterior conservado, y verificarla antes de cambiar la configuracion. No restaurar sobre la base actual: se perderian los registros posteriores al respaldo. Una migracion inversa elimina los campos y tabla nuevos; no ejecutarla sin exportar esos registros y autorizacion explicita. Conservar la base actual para reconciliar los cambios posteriores.

La eliminación de una cámara exige confirmación explícita del administrador y elimina también sus zonas, análisis, detecciones, evaluaciones y alertas, incluidas revisiones y notas. Conserva la auditoría y no elimina PDF ya descargados. Se puede desactivar para conservar el historial. Administradores ven todas las fuentes; guardias solo fuentes y zonas habilitadas. La revision requiere POST con CSRF y deja auditoria. No hay cambios en las cuentas ni en el contrato de login.

## Archivos de este incremento

- Acceso y presentacion: `accounts/forms.py`, `templates/accounts/login.html`, `templates/base.html`, `static/css/accessibility.css`, `static/js/app.js`, `static/js/theme.js`.
- Avisos: `operations/notifications.py`, `static/js/notifications.js`, `templates/partials/notifications.html`, `templates/operations/processing_alert.html`, `templates/operations/processing_alerts.html`, `config/urls.py`.
- Reglas e historial: `operations/models.py`, `operations/migrations/0008_accessible_alerts.py`, `operations/vision.py`, `operations/zones_engine.py`, `operations/zone_forms.py`, `operations/zone_views.py`, `static/js/zones.js`, `operations/video.py`, `operations/reports.py`, `templates/operations/alert_detail.html`.
- Entrenamiento: `scripts/train_vision.py`, `docs/ENTRENAMIENTO.md`.
- Pruebas: `accounts/tests/test_login_ui.py`, `operations/tests/test_notifications.py`, `operations/tests/test_training.py`, `scripts/check_video_ui.py`.
- Documentacion: `README.md`, `docs/AVISOS.md`, `docs/VISION.md`, `docs/TRAZABILIDAD.md`, `docs/VALIDACION.md`. Se conservaron los cambios que ya existian en estos y otros archivos.
