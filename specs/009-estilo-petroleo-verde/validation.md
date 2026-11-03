# Validación 009

20-10-2026. Implementación autorizada por «Dale»: `static/css/identity.css` y su inclusión final en `templates/base.html`. Mantiene contratos, datos y lógica; no hubo migraciones. Se conservaron cambios previos presentes en el árbol Git.

## Ejecución actual

- `manage.py check`: sin incidencias.
- `manage.py test accounts.tests.test_login_ui --noinput`: una prueba aprobada, sin base de datos por ser SimpleTestCase.
- `manage.py collectstatic --noinput`: completado; identidad incorporada y recursos procesados.
- `scripts/check_identity_ui.py`: 192 combinaciones aprobadas en Edge 155.0.4283.62: 20 rutas de administrador y 12 de guardia, ambos temas, anchos 1440/768/390. HTTP 200, sin desbordamiento horizontal ni errores JavaScript; Perfil abre, Escape cierra y devuelve foco. Contraste de tokens de texto principal/secundario sobre fondo/panel y texto de botón sobre primario >=4,5:1. Capturas y reporte en `runtime/ui/identity/`, fuera de Git.
- Revisión visual de capturas: acceso oscuro 1440/320; resumen claro y oscuro 1440; confirmación de eliminación oscura 390. Sin solapamientos observados en estas capturas. No equivale a inspección humana de las 192 capturas ni a certificación WCAG.
- `scripts/check_theme_ui.py`: 12 comprobaciones aprobadas; horario 09:00/21:00, foco/entrada conservados, elección manual, pestañas, suspensión, almacenamiento y dos zonas horarias. Sin errores JavaScript. No se cambió theme.js.
- Ruff del nuevo runner y `git diff --check` de archivos rastreados afectados: aprobados.

## Intentos y límites

El entorno restringido bloqueó PostgreSQL; el primer intento fuera de él confirmó que estaba apagado. Se inició PostgreSQL portátil para las pruebas. Los runners crean y eliminan bases PostgreSQL de prueba, sin usar SQLite ni modificar registros operativos. La primera ejecución del runner nuevo detectó una configuración incorrecta de su fixture: plaza de visita sin `is_parking`; se corrigió exclusivamente la fixture y se repitió completa.

La suite anterior `check_video_ui.py` pasó el acceso en cinco anchos y los recorridos iniciales de zonas, pero se detuvo en línea 549 porque espera dos elementos video y la vista actual muestra uno. No se alteró la aplicación ni esa aserción para obtener aprobación. Esa suite no se declara aprobada. El nuevo runner comprueba presentación de Monitoreo con una referencia de video sintética ausente, no reproducción/inferencia. No se repitió la suite funcional completa ni se midió precisión, rendimiento o usabilidad de campo.

Se inició solo el servidor web local en `http://127.0.0.1:8000/` para revisión del diseño, sin iniciar worker YOLO. PostgreSQL queda iniciado; no garantiza continuidad tras reinicio. Aceptación visual del usuario pendiente.

## Ajuste posterior solicitado por el usuario

Corrección del 21-10-2026 tras aclaración: el usuario pide margen INTERIOR entre contenido y borde, no separación exterior. Se corrige también la regla base source-row (antes padding 22px 0) a 24px; identidad añade 28px en escritorio y 24px en móvil. collectstatic y diff check correctos. Render de componente con las seis hojas CSS reales en Edge: padding calculado 24/28px a 514/1440px y sin desbordamiento; captura móvil inspeccionada. Evidencia sintética local en runtime/ui/card-padding-514.png y card-padding-1440.png; no es captura de registros operativos ni comprobación del servidor abierto por el usuario.

21-10-2026, segunda solicitud de separar tarjetas en Reportes, Alertas, Entradas y visitas y Cámaras: las cuatro plantillas reutilizan source-list/source-row. Se aumenta gap compartido a 24 px (20 px móvil), conservando padding interior. collectstatic y diff check ejecutados correctamente. Sin servidor uvicorn/runlocal activo al comprobar procesos; requiere iniciar la aplicación para servir el manifiesto actualizado. No se afirma comprobación visual de una sesión operativa.

21-10-2026: solicitud directa de retirar Administración (Usuarios y Configuración) del lateral por duplicación con Perfil. Retirado únicamente ese bloque en base.html; inspección confirma Gestionar/Configurar en account.html, conservando condición de administrador y rutas existentes. Sin cambios de permisos ni backend.

21-10-2026: solicitud directa de mayor margen en tarjetas de Cámaras, Entradas y visitas y Reportes. Se ajusta el componente compartido `.source-list > .source-row`: 24 px interiores y 18 px entre tarjetas; móvil 20/16 px. Inspección CSS, collectstatic y diff check correctos. No se ejecutó otra suite funcional por este ajuste de espaciado. No se encontró servidor Uvicorn en puerto 8000 al revisar procesos; cambios preparados para el siguiente arranque. Sin cambios de datos.

Se neutraliza el relleno nativo de autocompletado en campos de acceso con sombra interior del fondo y color de texto del tema; margen interior izquierdo de 14 px. Pie lateral sustituido por ParkVision IA / Todos los derechos reservados; insignia MP4 retirada del Inicio y fecha conservada. Es una leyenda de interfaz solicitada, sin asignar licencia al código.

Prueba actual de acceso: 1 aprobada. collectstatic y diff check de los archivos afectados correctos. Edge comprobó autocompletado forzado mediante CDP (selector :-webkit-autofill activo), fondo y texto calculados iguales al tema, padding 14 px y ausencia de desbordamiento a 390 px, en claro/oscuro. Captura oscura inspeccionada. Evidencia local `runtime/ui/identity/login-autofill-{dark,light}-390.png`; comprobador local en `runtime/check_login_refinement.py`. Servidor web propio reiniciado para actualizar plantillas/estáticos; sin cambios operativos ni nueva suite backend completa.
