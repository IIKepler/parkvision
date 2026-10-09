# Validación y pruebas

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

## ¿Qué se comprobó?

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

## Qué sigue pendiente

El flujo de MP4 y YOLO está comprobado funcionalmente, pero siguen pendientes:

- cámaras conectadas,
- precisión de detección con datos anotados,
- ocupación por visión,
- alertas reales,
- validación humana,
- reportes de operación.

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
