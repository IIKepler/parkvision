# Validación y pruebas

## 10-12-2026 · Comparación PyTorch y ONNX en COCO128

En las 128 imágenes, ambos formatos devolvieron las mismas 248 detecciones emparejadas por imagen y clase (211 personas, 15 autos, 8 motos, 7 buses y 7 camiones). Con PyTorch en la GPU del equipo y ONNX Runtime en CPU, 247 cajas superaron el umbral de superposición de 0,98; una caja de persona alcanzó 0,97939. La mayor diferencia absoluta de confianza fue 0,00250. Al ejecutar ambos en CPU, todas las cajas superaron 0,98, con mínimo 0,99988. Se contrastaron predicciones del modelo, sin medir precisión contra etiquetas ni ensayar vehículos a escala. Los resultados por ejecución se guardaron en `runtime/qa/onnx-parity-gpu.json` y `runtime/qa/onnx-parity-cpu.json`. [Parámetros de exportación y posprocesamiento](VISION.md).

## Vigente · mosaico, métricas y cámara local · 09-11-2026

194 pruebas PostgreSQL aprobadas frente a línea base de 172; recorridos Edge de mosaico/vivo sintético y Visitas, ambos roles/temas; inferencia local de humo aprobada con pesos existentes. Migraciones 0013/0014 con respaldo restaurado y 27 tablas/8.694 filas previas idénticas. [Evidencia detallada y pruebas pendientes](../specs/012-monitoreo-mosaico/validation.md). Sin Android real, precisión, piloto o aceptación del usuario. Las notas inferiores describen etapas anteriores; «ocupación por visión pendiente» se refiere a campo, no a la estimación MP4 ya implementada.

## Monitoreo de estacionamientos (17 de octubre de 2026)

146 pruebas backend completas aprobadas y 21 focalizadas finales; PostgreSQL aislado. Edge 155 verifica modo manual/detección, vencimiento acelerado, pausa, búsqueda, recarga y reconocimiento; claro/oscuro a 1440/390/320, cero errores JS. 41 polígonos operativos, ninguno clasificado de visitas sin confirmación. Migración 0012 y respaldo custom restaurado en otra base; filas anteriores de 13 tablas conservadas. Web/worker locales iniciados. [Evidencia, incidencias corregidas y límites](../specs/007-monitoreo-estacionamientos/validation.md). Precisión y aceptación del usuario pendientes.


## Entradas y visitas MP4 (14 de octubre de 2026)

121 pruebas backend antes y 135 después, aprobadas contra PostgreSQL aislado. Incluye límites temporales, salida manual, registro tardío, permisos/CSRF, snapshots, eliminación y migración aditiva. ByteTrack real probado con cajas sintéticas; no se mide precisión YOLO. Edge 155 verifica visita, reloj compartido, aviso fuera de Monitoreo y PDF. Suite anterior completa aprobada tras corregir una carrera de interfaz al cancelar inmediatamente después de solicitar análisis: ambos botones quedan deshabilitados durante la solicitud. Se mantienen roles, polígonos, Perfil/tema y avisos previos.

0011 aplicada con autorización y respaldo custom; comparación de registros anteriores de diez tablas sin cambios. Web HTTP 200 y worker con bloqueo/heartbeat vigente; sin migraciones pendientes. Ruff de aplicación/config/tests/scripts, dependencias y esquema correctos; `ruff check .` también alcanza scripts antiguos de `.archify` y encuentra 15 incidencias ajenas, no modificadas. [Evidencia, archivos, incidencias y límites](../specs/006-entradas-visitas-mp4/validation.md).

## Eliminación de zonas (14 de octubre de 2026)

115 ejecuciones backend antes y 121 después, aprobadas en PostgreSQL aislado; seis casos nuevos cubren confirmación, permisos/CSRF, aislamiento entre zonas, revisiones, rollback y worker intercalado. Suite UI completa Edge 155 aprobada, lista/confirmación en claro/oscuro a 1440/390/320 px, teclado, cancelación, PDF actualizado y cámara conservada. Cero errores JavaScript. No se eliminaron zonas operativas. Ruff, estáticos y consistencia de migraciones correctos; 0010 de choices (SQL no-op) aplicada con autorización tras respaldo y comparación sin cambios de ocho tablas. Aplicación local HTTP 200, worker disponible y sin migraciones pendientes. [Archivos, evidencia y límites](../specs/003-zonas-avisos-reportes/validation.md).

## Zonas poligonales (13 de octubre de 2026)

87 pruebas base aprobadas antes; 115 ejecuciones finales aprobadas (9 casos nuevos más 19 regresiones heredadas repetidas). Validación geométrica, centro/borde frente a envolvente, snapshots, permisos, JSON inválido, PDF y migración aditiva probados en PostgreSQL aislado. Suite Edge 155 completa en escritorio/móvil y claro/oscuro, prueba táctil/bandas negras y capturas revisadas; cero errores JavaScript. PDF renderizado e inspeccionado. Ruff, dependencias, estáticos y consistencia de migraciones correctos.

0009 aplicada con autorización después de respaldo custom (631015 bytes); filas de ocho tablas conservadas. Web local HTTP 200, procesador con bloqueo real/heartbeat vigente, sin migraciones pendientes. No se midió precisión ni se entrenó YOLO; restauración integral del respaldo no probada. Archivos, incidencias iniciales corregidas, comandos/evidencia y límites en [validación 003](../specs/003-zonas-avisos-reportes/validation.md).

## Nombre Perfil T-005-05 (11 de octubre de 2026)

Tres pruebas de cuenta antes/después aprobadas en PostgreSQL separado; suite UI completa aprobada en Edge 155, ambos roles, temas y escritorio/móvil, cero errores JavaScript. Solo etiquetas de dos templates, pruebas y documentación; sin CSS/JS ni cambios de permisos. [Evidencia y límites](../specs/005-diseno-espacio-personal/validation.md).

## Ubicación del tema T-005-04 (11 de octubre de 2026)

Botón claro/oscuro devuelto a la barra superior por petición explícita; el resto del menú se conserva. Tres pruebas de cuenta antes/después aprobadas contra PostgreSQL; suite UI completa aprobada en Edge 155, con teclado, tema visible fuera del menú, ambos roles, escritorio/móvil, persistencia y horario integrado. Cero errores JavaScript, Ruff y diff correctos. Primer intento interrumpido por espera de Cancelado en análisis sintético; repetición sin modificar ese flujo aprobada. Capturas revisadas; sin cambios de CSS/JS, esquema o datos. Detalles y pruebas no repetidas en [validación 005](../specs/005-diseno-espacio-personal/validation.md).

## Diseño y Mi espacio T-005-03 (11 de octubre de 2026)

- Integración autorizada tras aprobar la maqueta. Backend: **84 pruebas antes y 87 después**, correctas contra PostgreSQL; ejecución posterior de 25,430 s. Tres pruebas nuevas comprueban acciones comunes, logout no disponible por GET, permisos efectivos y ausencia del menú en acceso anónimo.
- Suite `scripts/check_video_ui.py` completa antes y después en Edge **155.0.4283.45**. Nuevas comprobaciones: teclado, Escape/cierre y foco, clic fuera, contenido sin desplazamiento, navegación real a usuarios/configuración, permisos de guardia, tema desde el menú, logout y exclusión con avisos. Una alerta nueva abre los avisos y retrae Mi espacio. Se mantiene la prueba de aviso sin robar foco al formulario.
- Claro/oscuro a 1440, 390 y 320 px; acceso también 1024 y 768 px. Capturas de cuenta, acceso, resumen y navegación móvil inspeccionadas; iconos locales visibles, sin desbordamiento horizontal en las rutas probadas. Se conservan reproducción, recuadros, reanálisis/cancelación, edición, eliminación confirmada, zonas/revisión, PDF y sonidos selectivos. Cero errores JavaScript.
- Suite independiente `scripts/check_theme_ui.py` aprobada: límites horarios, cambio sin recarga y sin pérdida de texto/foco, elección manual/expiración, pestañas, suspensión y almacenamiento bloqueado/inválido, America/Santiago y Asia/Tokyo. El horario 09:00/21:00 no fue modificado.
- QA aislada `test_parkvision_qa_t00503_20261011`, archivos sintéticos temporales y servidor ASGI retirados por el runner. No se modificaron datos operativos ni se entrenó YOLO. Sin modelos, migraciones, rutas/API o dependencias nuevas.
- Ruff y preparación de estáticos correctos. Evidencia local excluida de Git: `runtime/ui/video-results.json`, `theme-results.json` y capturas `video-*.png`. No equivale a certificación de accesibilidad, validación con mayores, precisión YOLO o sitio piloto. Se comprobó Edge, no una matriz de navegadores antiguos.

Archivos y trazabilidad de esta integración: [validación 005](../specs/005-diseno-espacio-personal/validation.md).

## Cierre de T-002-06 (11 de octubre de 2026)

Se revisaron Git y el reporte guardado de la ejecución del 10. Ruff y `git diff --check` aprobados nuevamente; 204 enlaces locales resueltos y 43 tablas con columnas coherentes en los 33 Markdown pendientes. Único archivo no Markdown modificado: `scripts/check_video_ui.py`. Se preservó la documentación SDD pendiente. No se repitieron suites funcionales ni se comprobó disponibilidad de servicios el 11; los resultados siguientes conservan su fecha real.

## T-002-06: regresión UI de eliminación (10 de octubre de 2026)

- Autorizada después de la entrega documental SDD. Único cambio de código: `scripts/check_video_ui.py`; sin cambios en vistas, templates, permisos, rutas, esquema o dependencias.
- Backend: 84 pruebas aprobadas antes (24.979 s) y después (25.463 s), contra PostgreSQL separado. Se detectaron inicialmente restricciones de conexión y luego timeout porque el servidor estaba detenido; PostgreSQL existente se inició con autorización, sin reinicializar datos. Los mensajes de video inválido y evaluación sin muestras corresponden a casos negativos de la suite, que terminó con `OK`.
- UI antes: timeout al buscar `Retirar`, confirmando el selector obsoleto. UI final: suite completa aprobada en Edge 155.0.4283.45, cero errores JavaScript. Durante el ajuste se corrigió también el selector del CSRF, limitado al formulario de eliminación.
- Nuevas verificaciones: selección explícita de cámara sintética por nombre; advertencia y checkbox obligatorio; cancelar conserva ambas fuentes y la alerta revisada; intento sin confirmar bloqueado por HTML y rechazado por servidor con CSRF válido; eliminación confirmada retira fuente/alerta y mantiene la otra fuente reproducible. Se mantienen las regresiones de acceso, permisos, videos, recuadros, reanálisis, zonas, revisión, PDF, avisos y horario.
- Confirmación en claro/oscuro a 1440, 390 y 320 px, sin desbordamientos horizontales. Capturas escritorio claro y móvil oscuro inspeccionadas visualmente, sin solapamientos. Reporte y capturas en `runtime/ui/video-results.json` y `video-camera-delete-*.png`, fuera de Git.
- `collectstatic`, Ruff sobre el script y `git diff --check` correctos; avisos de normalización CRLF/LF ya presentes en documentación. No se ejecutó `check_theme_ui.py` independiente, entrenamiento, inferencia real ni validación de campo.
- Pruebas con base `test_parkvision_qa_t00206_20261010`, MP4 sintéticos y medios temporales. El runner eliminó su base de QA y detuvo su servidor ASGI al finalizar. PostgreSQL local queda iniciado. Ninguna cámara operativa fue eliminada; sin commit, push ni despliegue.

Comandos ejecutados desde la raíz, backend y UI de forma secuencial:

```powershell
$env:POSTGRES_DB = 'parkvision_qa_t00206_20261010'
.\.venv\Scripts\python.exe -B manage.py test accounts operations --noinput
.\.venv\Scripts\python.exe -B manage.py collectstatic --noinput
.\.venv\Scripts\python.exe -B scripts/check_video_ui.py
.\.venv\Scripts\python.exe -B -m ruff check scripts/check_video_ui.py
git diff --check
```

El override de `POSTGRES_DB` se aplicó solo a los procesos de prueba; no se editó `.env`. En una consola interactiva nueva, no reutilizar ese override para iniciar la aplicación operativa. El script y Django crean la base con prefijo `test_`; no ejecutar suites simultáneas contra el mismo nombre de QA.

## Adaptación documental SDD (10 de octubre de 2026)

Las specs relacionan requisitos con código y comprobaciones históricas. La entrega documental inicial no modificó comportamiento ni volvió a ejecutar suites: entonces el último registro backend era de 84 pruebas el 9 de octubre y la revisión de navegador era del 8. Se detectó el selector de retiro anterior y se propuso T-002-06, autorizada posteriormente. Controles de esa entrega en [VALIDACION_SDD](VALIDACION_SDD.md); estado consolidado y ejecuciones posteriores en [ESTADO_PROYECTO](ESTADO_PROYECTO.md).

## Eliminación confirmada de cámaras (9 de octubre de 2026)

- 84 pruebas de `accounts` y `operations` aprobadas contra PostgreSQL; Ruff sin incidencias en los módulos y pruebas modificados.
- La página solicita confirmación explícita y advierte la pérdida permanente del video, análisis, detecciones, zonas, evaluaciones, alertas, revisiones y notas. GET, cancelar o POST sin confirmar conservan los datos. Solo administradores, con POST y CSRF, pueden eliminar.
- Pruebas con archivos temporales verifican eliminación de dependencias protegidas y MP4, conservación de otra cámara y auditoría, rollback ante un error y continuidad del procesador cuando se elimina una fuente durante el análisis. El encolado de zonas ignora análisis eliminados.
- Sin cambios de esquema ni migraciones. Los PDF ya descargados permanecen en el equipo. Un MP4 bloqueado por Windows durante una transmisión puede quedar pendiente de limpieza, según el comportamiento existente. No se eliminaron cámaras operativas para probar la función ni se realizó validación visual en navegador.

## Tema automático y documento técnico (8 de octubre de 2026)

- 79 pruebas antes y 79 después, aprobadas contra PostgreSQL. Ruff, `pip check`, `collectstatic` y `git diff --check` correctos; este último informa avisos de normalización de saltos de línea existentes. Sin cambios de esquema, dependencias, permisos ni contratos de API.
- `scripts/check_theme_ui.py`, Edge 154.0.4258.62: 00:00, 08:59:59, 09:00, 20:59:59, 21:00 y 23:59:59; cambios de las 09:00/21:00 sin recarga ni pérdida de foco/texto; elección manual entre páginas/pestañas, expiración, regreso tras suspensión y almacenamiento bloqueado o inválido. Hora local comprobada en America/Santiago y Asia/Tokyo, independiente del tema del sistema operativo. Cero errores JavaScript.
- `scripts/check_video_ui.py`: suite completa de acceso, permisos, MP4, recuadros, reanálisis, zonas, revisión, PDF, avisos superpuestos y sonido aprobada. Claro/oscuro a 1440, 390 y 320 px, acceso también a 1024 y 768 px. Nuevas comprobaciones con reloj controlado en el login y panel reales. Capturas automáticas de acceso/panel claro/oscuro revisadas visualmente; sin desbordamientos horizontales ni errores JavaScript.
- Inventario técnico comprobado con `sys.version`, metadatos de paquetes, `SELECT version()`, `git --version` y SHA-256 del modelo local. Python local 3.12.4 difiere de la imagen 3.12.13 declarada. PostgreSQL operativo 17.11. Documento `PROYECTO_Y_DECISIONES_TECNICAS.md` distingue estado funcional, pruebas, propuestas de justificación y limitaciones.
- Límites: el horario depende del reloj/zona del equipo; temporizadores de pestañas suspendidas pueden retrasarse hasta el retorno. No se modificó la zona horaria de los registros. No se ejecutaron entrenamiento, benchmark de alternativas ni despliegue Docker. No equivale a validación de uso por adultos mayores o en sitio piloto.

## Avisos superpuestos (8 de octubre de 2026)

- Columna reservada retirada. Campana con contador en la barra superior y panel Popover cerrado al entrar; no desplaza ni reduce el contenido.
- 78 pruebas antes del ajuste y 79 después, correctas en PostgreSQL. Sin cambios de modelos, migraciones, permisos ni contratos de API.
- Edge 154: abrir con teclado/botón, cerrar con X/Escape/clic fuera, contador, apertura automática sin quitar el foco al campo activo y ausencia de reapertura por consultas repetidas. Se conservan tono selectivo, revisión e historial.
- Suite visual completa en claro/oscuro a 1440, 390 y 320 px, sin errores JavaScript ni desbordamiento horizontal. Capturas del panel superpuesto en escritorio/móvil y del panel principal sin columna revisadas visualmente.
- Archivos de interfaz: `templates/base.html`, `templates/partials/notifications.html`, `static/js/notifications.js`, `static/css/accessibility.css`. Icono Lucide local y licencia ISC; pruebas en `test_notifications.py` y `check_video_ui.py`. Alcance y trazabilidad actualizados.

## Acceso accesible y avisos (8 de octubre de 2026)

- Antes de los cambios: 67 pruebas correctas en PostgreSQL. Después: 78 pruebas correctas, incluidas reglas de persona/vehículo, umbrales estrictos, falta de clases en análisis antiguos, permisos/CSRF, deduplicación, recuperación, revisión e historial protegido.
- Ruff, comprobación de Django y dependencias sin errores; modelos y migraciones coinciden. Migración 0008 aplicada después del respaldo local `runtime/backups/before-accessible-alerts-20261007.dump` (119583 bytes). No se probó una restauración completa.
- Edge 154.0.4258.62: acceso claro/oscuro a 1440, 1024, 768, 390 y 320 px; controles de al menos 44 px, teclado, mostrar contraseña, foco en errores y logo cargado. Pantallas operativas a 1440, 390 y 320 px, sin desbordamiento horizontal ni errores JavaScript. Capturas revisadas visualmente; no equivale a certificación WCAG ni a una prueba con usuarios mayores.
- Aviso real de fixture desde Configuración, fuera de Monitoreo; fecha, motivo, revisión y persistencia comprobados. Web Audio: tono de habilitación, tono único para procesamiento detenido y silencio para error de archivo. Se instrumentó la creación de osciladores; no se comprobó el volumen físico de los altavoces.
- Formulario de zonas: elegir regla de persona muestra 5 s, vehículo restringido 30 s; volver a presencia restaura el umbral editable anterior. Reproducción, reanálisis, cancelación, overlays, permisos, revisión de alerta y PDF mantienen las pruebas existentes.
- Modelo local YOLO26s cargado en NVIDIA RTX 3050 Ti Laptop GPU; clases disponibles person, car, motorcycle, bus, truck. No se midió precisión de personas ni vehículos.
- Script de entrenamiento: CLI y comprobador de datasets verificados con imágenes sintéticas; rechaza etiquetas ausentes, cajas inválidas, clases fuera de rango, imágenes idénticas entre particiones y instrucciones de descarga. No se ejecutó entrenamiento completo ni se sustituyeron pesos; falta dataset etiquetado real.
- Pendientes: visitas/autorizaciones verificables, desconexión de cámaras en vivo, avisos con navegador cerrado y validación de campo. Alcance y recuperación en AVISOS.md; entrenamiento en ENTRENAMIENTO.md.

## Zonas, alertas y PDF (2 de octubre de 2026)

- 67 pruebas correctas contra PostgreSQL: geometría, umbral temporal, cortes por muestras vacías o ausentes, deduplicación, revisiones, permisos, CSRF, revisión humana no sobrescribible y preservación del historial. Incluye recuperación de evaluaciones interrumpidas sin cargar YOLO y encolado automático tras completar inferencia.
- Exportación PDF validada mediante pypdf, texto con caracteres especiales escapado, prueba de varias páginas con 45 alertas y notas largas, y revisión visual de la descarga con Poppler.
- Edge 154: zona dibujada sobre MP4 sintético, evaluación de detecciones conocidas, alerta confirmada con nota y PDF descargado. Claro/oscuro a 1440, 390 y 320 píxeles, sin desbordamiento horizontal ni errores JavaScript.
- Franja amarilla retirada, sin modificar ajustes de seguridad. Capturas y PDF de QA en `runtime/ui/`, excluidos de Git.
- No se validó precisión de YOLO ni ocupación en terreno. No hay sitio piloto; la prueba usa datos sintéticos identificados y no añade zonas ni alertas ficticias a la base operativa.
- Aplicación reiniciada con `runlocal`: login HTTP 200, procesador con bloqueo activo y heartbeat vigente. Ruff, dependencias, migraciones pendientes y revisión de formatos/secretos sin incidencias.

## Reanálisis y arranque (2 de octubre de 2026)

- Diagnóstico operativo: web `runserver` activa, procesador ausente, heartbeat vencido y solicitud 7 de Prueba en cola. Se reactivó el procesador sin borrar ni recargar el MP4; completó 225 muestras al 100 %.
- `python manage.py test accounts operations --noinput`: 49 pruebas correctas contra PostgreSQL. Nueva regresión para reanalizar un video completado, deduplicar solicitudes y retomarlo al volver el procesador, conservando el resultado anterior.
- `runlocal`: pruebas controladas de arranque conjunto, reutilización del procesador, limpieza de procesos propios, fallo del procesador, fallo al iniciar web, puerto ocupado, base no disponible y configuración HTTP local.
- Ruff: sin incidencias. No se mide precisión del detector ni se modifican pesos en esta corrección.
- `scripts/check_video_ui.py`: Edge 154, claro/oscuro a 1440, 390 y 320 píxeles; reanálisis, mensaje de espera y cancelación comprobados, sin errores JavaScript. La prueba selecciona explícitamente la primera fuente después de cargar su estado.
- Arranque operativo con `runlocal`: login HTTP 200, bloqueo del procesador ocupado y heartbeat vigente. Se comprueba el bloqueo real para no confundir un heartbeat reciente con un proceso que ya terminó.

## YOLO local (21 de septiembre de 2026)

- `python manage.py test accounts operations --noinput`: 39 pruebas correctas contra PostgreSQL, incluyendo cola, duplicados, auditoría, permisos, CSRF, cancelación, muestras vacías, aislamiento entre fuentes y fallos de decodificación/sincronización.
- Las pruebas deterministas de inferencia usan un detector controlado y MP4 generado con OpenCV; verifican persistencia y tiempos, no precisión de YOLO.
- `python scripts/check_video_ui.py`: Edge 153, PostgreSQL de prueba separado y MP4 sintético. Visor, recuadros, pausa, avance, muestra vacía, activación/desactivación de recuadros, cola y cancelación comprobados; cero errores JavaScript.
- Modo claro y oscuro a 1440, 390 y 320 píxeles, sin desbordamiento horizontal en las pantallas probadas. Los recuadros de esta prueba son una fixture conocida, no inferencia del modelo.
- MP4 operativo de 45 segundos: YOLO26s, entrada 1280, umbral 0.35, 225 muestras en NVIDIA RTX 3050 Ti Laptop GPU. Trabajo completado, resultados persistidos y detecciones presentes. A los 20 segundos se registraron 6 cajas de autos; no es un conteo validado del total real.
- La vista cenital produce omisiones; no se midió precisión, recall, vehículos únicos, latencia garantizada ni capacidad de múltiples cámaras. No se implementó ocupación por espacio.
- Capturas e informes permanecen en `runtime/ui/`, fuera de Git. No se validó RTSP ni Docker con YOLO.

## Verificación de videos locales y tema (16 de septiembre de 2026)

- `python manage.py test accounts operations --noinput`: 31 pruebas correctas contra PostgreSQL.
- Carga de varios archivos, rechazo por extensión/cabecera/tamaño, permisos de guardia, protección CSRF y auditoría.
- Entrega autenticada: archivo completo, HEAD, rangos parciales y de sufijo, rangos inválidos y archivo ausente.
- `python scripts/check_video_ui.py`: Edge 153, servidor ASGI y base PostgreSQL de prueba separada, con MP4 generado sintéticamente.
- Navegador: carga de dos videos, reproducción, pausa, avance, bucle, edición, desactivación y retiro; permisos de guardia.
- Temas claro/oscuro en 1440, 390 y 320 píxeles, sin desbordamiento horizontal en las pantallas revisadas ni errores de JavaScript. Persistencia al navegar/recargar y botón funcional si el almacenamiento del navegador está bloqueado.
- Capturas e informe en `runtime/ui/video-*.png` y `runtime/ui/video-results.json`, excluidos de Git.

Esta comprobación histórica no incluía inferencia ni el archivo del usuario; el incremento de YOLO se documenta arriba. No evaluó RTSP ni Docker.

Para repetir la revisión visual, instalar `requirements-ui.txt` y ejecutar primero `python manage.py collectstatic --noinput`. El script crea y elimina una base de prueba, inicia un servidor temporal y no modifica los registros de la base operativa.

## Resumen histórico de la primera etapa

La primera etapa del proyecto se validó principalmente en la parte de administración y seguridad del sistema. Esto incluye:

- acceso al sistema,
- permisos por rol,
- creación y edición de usuarios,
- historial y auditoría,
- funcionamiento base del proyecto con PostgreSQL.

## Resultado general

La parte principal que sí se validó es la base de administración del sistema. Se comprobó que:

- un usuario puede iniciar sesión,
- un administrador puede gestionar usuarios,
- un guardia no puede acceder a funciones de administración,
- los cambios quedan registrados,
- la app funciona con PostgreSQL local.

## Qué sigue pendiente actualmente

El flujo de MP4 y YOLO está comprobado funcionalmente, pero siguen pendientes:

- cámaras conectadas,
- precisión de detección con datos anotados,
- ocupación por visión,
- alertas sobre fuentes en vivo y autorizaciones verificables; visitas manuales con plazo MP4 disponibles desde el 14 de octubre,
- validación de campo y usabilidad con guardias; la revisión humana de alertas MP4 ya está implementada,
- reportes agregados de operación; la exportación PDF por análisis ya está implementada.

## Importante

La validación actual no mide precisión de modelos ni rendimiento de cámaras; comprueba administración, reproducción y flujo de análisis local.

## Recomendación

Para las siguientes etapas, cada prueba debe documentarse con claridad:

- qué equipo se usó,
- qué se observó,
- qué falló o no,
- qué datos fueron reales y cuáles no,
- qué condiciones de luz o video se usaron.

Esto ayuda a mantener una evaluación honesta, útil y clara para todos.


Corrección visual T-007-05 (17-10-2026): 15 pruebas de monitoreo aprobadas y Edge ampliado aprobado. Cero navegaciones documentales, redimensionamientos del lienzo o deshabilitaciones periódicas de controles en el ensayo de sincronización; foco/nodos conservados, contornos solo verde/rojo, desconocido sin borde y gestión solo lateral. Capturas claro/oscuro a tres anchos actualizadas y revisadas. Web 8000 sirve estáticos nuevos, worker conservado. Detalle y límites en validación 007.

## 16-11-2026 · Visitas operativas

71 pruebas PostgreSQL aprobadas: nuevas visitas, visitas históricas, workspace, notificaciones, revisión y monitoreo. Incluyen 7.199/7.200/7.201 s, permisos de contacto, validación, CSRF, salida/revisión independientes. La primera combinación encontró fixture Installation ausente tras flush de otra prueba; se preparó explícitamente en la prueba concurrente y la combinación final pasó. Edge: evidencia y límites en specs/013-operacion-vivo/validation.md. Migración 0015 aplicada con restauración y comparación previas; 33 tablas/536 filas originales conservadas. Sin pruebas SMS, nueva precisión YOLO ni piloto.

## 16-11-2026 · Indicador de visitas en Inicio

T-013-18: 48 pruebas PostgreSQL y QA Edge de 16 capturas aprobados. Cuenta visitas sin salida, incluidas vencidas; métricas sin datos personales. Encabezado sin atajos duplicados. Sin migración/cambio de API. Evidencia en validación de spec 013.

## 16-11-2026 · Mapa espacial vivo

T-013-19: combinaciones de 55 y 65 pruebas PostgreSQL aprobadas, con repetición de 7 pruebas del mapa. Edge 16 capturas, guardado, roles, ampliación y desconexión aprobados con medios/estados sintéticos. Migración 0016 aplicada después de restauración/comparación: 35 tablas/551 filas anteriores intactas. MAPA_ESTACIONAMIENTO.md y spec 013 detallan archivos, límites y recuperación. Sin ensayo de precisión o cámara real.

## 18-11-2026 · Editor espacial de Plazas

RF-013-16/T-013-22: 40 pruebas PostgreSQL y Edge con persistencia aislada/12 capturas aprobados. Crear, editar, arrastrar, girar al borde, cancelar y recargar sin conexión de cámara; roles/CSRF/revisión y caducidad desconocida comprobados. Migración 0017 aplicada tras respaldo restaurado/comparado, 36 tablas/591 filas previas preservadas. Evidencia y límites en validación 013; sin precisión de YOLO ni ensayo físico.

## 18-11-2026 · Cuatro vértices del mapa

RF-013-17/T-013-23: 42 pruebas PostgreSQL y recorrido Edge con 12 capturas aprobados. Cuatro puntos independientes, teclado, plaza girada, guardado/recarga y etiquetas sin %; validación de cuadriláteros inválidos y conservación de geometría de cámara. 0018 aplicada tras respaldo restaurado/comparado, 36 tablas/595 filas previas preservadas. Web/estático actualizado HTTP 200, sin iniciar cámara/análisis. Detalle en validación 013.

## 18-11-2026 · Video y detecciones automáticas

RF-013-19/T-013-25: 44 pruebas PostgreSQL aprobadas; scheduler con captura/inferencia controladas, bundle privado y regresiones de conexión/arranque. Edge final: 47 fotogramas analizados distintos en 6,009 s de fuente sintética, sin blancos ni retrocesos, cajas por fotograma, cero/caducidad/recuperación y 12 capturas aprobados. No son FPS físicos de YOLO. Web/worker recargados y estado de cámara detenida conservado; sin migraciones. Evidencia y límites en validación 013.

25-11-2026 · Monitoreo de tres cámaras. 37 pruebas PostgreSQL y un recorrido Edge con tres emisores MJPEG sintéticos aprobados. Detalles en [T-013-26](../specs/013-operacion-vivo/validation.md).

25-11-2026. Alta progresiva de una a cuatro cámaras: 51 pruebas PostgreSQL/Edge aprobadas con señales sintéticas. Migración 0020 aplicada tras comparar copia restaurada y datos previos. [Evidencia de T-013-27](../specs/013-operacion-vivo/validation.md).

## 08-12-2026 · Análisis simultáneo de cuatro señales MJPEG

Siete pruebas focalizadas aprobadas con PostgreSQL temporal y Edge. YOLO detectó personas y vehículos en las cuatro señales de prueba. Regresión general de 242 pruebas con tres fallos de cuentas reproducidos en la revisión previa. [Resultados y límites](../specs/013-operacion-vivo/validation.md).

RF-013-24 / T-013-30 · 15-12-2026. Mosaico con HTTP privado por cámara en tramos de 12 s, pausa en segundo plano y respaldo individual. Se conservan las rutas JPEG y JSON y el supervisor de inferencia. PostgreSQL local, 43 pruebas aprobadas. Edge con cuatro fuentes MJPEG sintéticas y detector local, scripts/check_three_camera_ui.py con PARKVISION_QA_TRAFFIC=1. En ventanas de 15 s con el mosaico activo, solicitudes nuevas a /monitoreo/vivo/ de 311 a 4 y 4. Imágenes distintas de la principal 56 frente a 58 y 58. Dibujos de los lienzos secundarios 57/57/58 frente a 57/55/57 y 56/56/57, incluidos posibles duplicados. Se verificaron detecciones positivas con bus.jpg, recuadros, desconexión independiente y reconexión. No mide bytes, facturación, latencia WAN ni cámaras físicas. Pendiente ensayo EC2/Vercel con ONNX.
