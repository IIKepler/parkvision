# Validación y pruebas

## Verificación de videos locales y tema (16 de septiembre de 2026)

- `python manage.py test accounts operations --noinput`: 31 pruebas correctas contra PostgreSQL.
- Carga de varios archivos, rechazo por extensión/cabecera/tamaño, permisos de guardia, protección CSRF y auditoría.
- Entrega autenticada: archivo completo, HEAD, rangos parciales y de sufijo, rangos inválidos y archivo ausente.
- `python scripts/check_video_ui.py`: Edge 153, servidor ASGI y base PostgreSQL de prueba separada, con MP4 generado sintéticamente.
- Navegador: carga de dos videos, reproducción, pausa, avance, bucle, edición, desactivación y retiro; permisos de guardia.
- Temas claro/oscuro en 1440, 390 y 320 píxeles, sin desbordamiento horizontal en las pantallas revisadas ni errores de JavaScript. Persistencia al navegar/recargar y botón funcional si el almacenamiento del navegador está bloqueado.
- Capturas e informe en `runtime/ui/video-*.png` y `runtime/ui/video-results.json`, excluidos de Git.

La prueba del contenedor no verifica el códec completo. El video del usuario todavía no se ha cargado; la compatibilidad de ese archivo debe comprobarse al reproducirlo. No se evaluó RTSP, inferencia, precisión, rendimiento de cámaras ni el despliegue con Docker.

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

No se puede decir aún que la parte de visión artificial o cámaras esté validada, porque aún no está implementada. Eso incluye:

- cámaras conectadas,
- detección automática,
- ocupación por visión,
- alertas reales,
- validación humana,
- reportes de operación.

## Importante

La validación actual no mide precisión de modelos ni rendimiento de cámaras. Solo confirma que la base administrativa funciona de manera consistente.

## Recomendación

Para las siguientes etapas, cada prueba debe documentarse con claridad:

- qué equipo se usó,
- qué se observó,
- qué falló o no,
- qué datos fueron reales y cuáles no,
- qué condiciones de luz o video se usaron.

Esto ayuda a mantener una evaluación honesta, útil y clara para todos.
