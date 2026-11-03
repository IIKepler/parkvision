# Plan 005

[Spec](spec.md). Propuesta aislada aprobada; integración autorizada el 11 de octubre mediante respuesta «Si».

1. Inspeccionar estructura de navegación y roles de `templates/base.html`, login y estilos existentes, sin cambiarlos.
2. Mostrar maqueta interactiva fuera de la aplicación: login, resumen y menú de cuenta. Usar logo existente, iconos Lucide del entorno de vista previa y datos explícitamente de ejemplo.
3. Comprobar teclado, cierre, roles de ejemplo, navegación local, contraste visual, claro/oscuro y tamaños escritorio/móvil.
4. Registrar resultado y esperar aprobación. Solo después, preparar integración mínima en base/login/CSS/JS y actualizar pruebas backend/UI pertinentes, incluyendo logout CSRF y permisos reales.

No añadir framework o CDN a ParkVision ni nuevas rutas. Las pantallas complementarias de la maqueta no ejecutan acciones operativas. Descartar la propuesta no requiere recuperar base o código, pues se conserva íntegra la aplicación actual.

## Integración T-005-03

- Cambiar `templates/base.html`, parciales locales de cuenta/iconos, login y envoltorio del dashboard; añadir `static/css/workspace.css` al final de la cascada. Conservar contenidos y formularios dinámicos.
- Usar Popover nativo, igual que los avisos, y sincronizar estado/foco desde `static/js/app.js`. Menú de navegación normal, sin simular roles ARIA de menú de aplicación. Avisos y cuenta mutuamente excluyentes.
- Iconos Lucide 0.468.0 locales con licencia ISC existente; no añadir paquetes ni llamadas CDN. Mantener `theme.js` y su contrato de botones.
- Agregar `accounts/tests/test_account_ui.py` y ampliar `scripts/check_video_ui.py` para teclado, roles, rutas, tema, logout y convivencia con alertas. Ejecutar suites completas antes/después en PostgreSQL aislado y revisar capturas reales.
- Sin migración ni cambios en API/modelos/procesador. Recuperación: retirar exclusivamente la integración visual descrita y su enlace CSS, preservando cambios ajenos; no restaurar ni reinicializar datos. No usar operaciones destructivas de Git.

## Ajuste T-005-04

El ajuste posterior T-005-05 cambia únicamente textos de `base.html` y `partials/account.html` a Perfil, con regresiones de etiquetas y documentación. Conserva DOM/IDs, CSS/JS, permisos y tema. Autorizado por petición directa, sin migración ni cambios de datos.

Mover únicamente el botón de tema de `partials/account.html` a `.topbar-place` en `base.html`, con el contrato existente de `theme.js`. Adaptar regresiones backend/UI a su ubicación visible sin abrir cuenta, verificar teclado y móvil. Sin cambios de CSS, JavaScript, rutas, datos o migraciones; conservar el resto del diseño. Autorizado por solicitud directa del usuario.
