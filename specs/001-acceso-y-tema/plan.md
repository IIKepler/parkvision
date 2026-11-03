# Plan 001

[Spec](spec.md). **Mapa retrospectivo**, no orden de volver a implementar. Fase actual: documentación. Ningún cambio de código, dependencias o datos previsto en esta entrega.

| Requisitos | Archivos existentes | Responsabilidad que se conserva |
|---|---|---|
| RF-001-01, RF-001-02, RNF-001-01 | [views](../../accounts/views.py), [services](../../accounts/services.py), [permissions](../../accounts/permissions.py), [settings](../../config/settings.py) | Acceso, bloqueo, mutaciones autorizadas y sesión |
| RF-001-03 | [vistas operativas](../../operations/views.py), [modelos](../../operations/models.py) | Configuración e historial; relaciones y transacciones existentes |
| RF-001-04 | [login](../../templates/accounts/login.html), [app.js](../../static/js/app.js), [accessibility.css](../../static/css/accessibility.css) | Formulario, foco, tamaño y teclado |
| RF-001-05 | [theme.js](../../static/js/theme.js), [base](../../templates/base.html) | Tema previo al render, reloj local, almacenamiento y eventos de retorno |

## Contratos y recuperación

Mantener rutas de [urls](../../config/urls.py), nombres de campos de login, POST con CSRF y permisos en servidor. No renombrar roles ni crear `core.test_settings`. Migraciones nuevas: ninguna. No aplicar ni revertir migraciones existentes durante esta adopción.

## Pruebas para cambios futuros autorizados

Repetir `accounts` en PostgreSQL aislado; para UI usar `check_theme_ui.py` y `check_video_ui.py`. Probar acceso permitido/denegado, sesiones previas, 09:00/21:00, almacenamiento bloqueado, teclado y móvil. En esta entrega se inspeccionan referencias; resultados previos en [validation](validation.md).

Riesgos: asumir que el reloj del equipo coincide con el del recinto, confundir flags de superusuario con rol, presentar controles grandes como accesibilidad certificada. Cambiar cualquiera de esas reglas requiere modificar spec y decisión correspondiente antes del código.
