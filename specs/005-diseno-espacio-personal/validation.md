# Validación 005

## T-005-05: nombre Perfil

11 de octubre: textos visibles y accesibles actualizados únicamente en `templates/base.html` y `templates/partials/account.html`. Tres pruebas de cuenta aprobadas antes/después contra PostgreSQL aislado; nuevas aserciones de Perfil y ausencia del nombre anterior. Suite UI completa aprobada en Edge 155.0.4283.45 con ambos roles, escritorio/móvil y claro/oscuro; cero errores JavaScript. Captura móvil oscura inspeccionada: título y opciones legibles, sin desbordamiento. Ruff aprobado. No se repitió backend completo ni suite horaria independiente; el horario integrado sí pasó en la suite UI. Base QA temporal eliminada, sin modificar registros operativos. Vista previa propia del puerto 8001 reiniciada y HTTP 200; servidor 8000 y YOLO sin cambios. No se modificaron CSS/JS, APIs ni permisos.

## Ajuste T-005-04: tema en barra superior

11 de octubre de 2026. Solo se mueve el botón entre `templates/partials/account.html` y `templates/base.html`; no se cambia CSS, JavaScript ni horario. Pruebas y documentación actualizadas para su ubicación fuera de Mi espacio.

Tres pruebas de `AccountInterfaceTests` aprobadas antes/después en PostgreSQL separado. `check_video_ui.py` ampliado verifica botón visible sin desplegar cuenta, ausencia dentro del menú, teclado/foco/estado, alternancia y persistencia; escritorio 1440 y móvil 390/320, ambos temas y roles. Suite UI completa finalmente aprobada en Edge 155.0.4283.45, cero errores JavaScript; capturas de barra superior escritorio claro/móvil oscuro inspeccionadas sin desbordamiento. La primera ejecución se detuvo esperando Cancelado (seguía En cola); repetición sin cambios en código de análisis ni relajación del test aprobada. Causa del fallo transitorio no diagnosticada; no se afirma haber corregido el motor.

Ruff y `git diff --check` aprobados. No se repitió la suite backend completa ni la suite horaria independiente: se conservan como evidencia de T-005-03, y la suite UI actual comprueba 09:00/21:00. Datos QA sintéticos y base `test_parkvision_qa_t00504_20261011` retirados por el runner. No se modificaron datos operativos. Vista web nueva en puerto 8001, HTTP 200, sin iniciar YOLO ni detener el servidor 8000.

11 de octubre de 2026. Se separan las pruebas iniciales de maqueta y las posteriores de la integración autorizada.

## Maqueta T-005-02

Fuente de propuesta: `parkvision-propuesta.html` en el directorio de visualizaciones de esta conversación; render de inspección y capturas bajo `runtime/ui/`, fuera de Git. El script de comprobación local vive junto a la propuesta y no requiere PostgreSQL.

T-005-02 comprobada en Edge 155.0.4283.45: ocho combinaciones de tema claro/oscuro y anchos exteriores 1440, 1024, 422 y 352 px; las dos últimas corresponden a un área de propuesta de 390 y 320 px por el margen del contenedor. Resultado: cero errores JavaScript y sin desbordamiento horizontal.

Verificado: apertura por teclado, Escape con retorno del foco, clic fuera, cierre sin mover el contenido, alternancia exclusiva de avisos/cuenta, recuperación de foco tras cambio de tema, controles por rol simulado, navegación a configuración, salida al login de ejemplo y retorno al panel. Usuarios/contraseñas de ejemplo son de solo lectura. Logo e iconos cargan. Se inspeccionaron capturas de menú en escritorio claro/móvil oscuro y acceso móvil oscuro; textos sin solapamientos.

La primera ejecución detectó un punto de clic de prueba cubierto por el menú en móvil; se cambió a la marca, fuera del menú. Se agregó comprobación de foco después de cambiar tema y se corrigió su retorno al botón visible. La última ejecución completa pasó después de regenerar el render de inspección. El primer intento dentro del entorno restringido se interrumpió sin resultados; las comprobaciones finales se ejecutaron con permiso para abrir Edge sin ventana.

Durante la fase de maqueta no se ejecutaron suites Django por no cambiar código de aplicación. El prototipo no comprobó autenticación, permisos efectivos, logout real, avisos automáticos ni horario productivo. La integración posterior se verificó por separado.

## Integración T-005-03

Autorizada por respuesta «Si» del usuario tras presentar la propuesta. Completada y verificada el 11 de octubre; pendiente de prueba personal del usuario, no de autorización de implementación.

- Backend PostgreSQL: 84 pruebas antes y 87 después, aprobadas. `AccountInterfaceTests` añade comprobaciones de acciones, markup/logout POST, GET 405, enlaces por rol y rutas restringidas incluso si un guardia tiene flags staff/superuser. Las pruebas existentes conservan la comprobación de CSRF y autenticación.
- `check_video_ui.py` pasó antes/después en Edge 155.0.4283.45. Menú real probado con Enter, Escape, botón de cierre, clic fuera y foco; abrir no desplaza contenido. Gestionar y Configurar navegan a sus rutas reales; guardia sin esas acciones y URLs 403. Logout real desde el menú y tema persistente comprobados.
- Avisos/cuenta mutuamente excluyentes. Alerta automática retrae cuenta; avisos fuera de Monitoreo conservan foco del formulario, contador, revisión y audio selectivo. MP4/overlays/reanálisis/cancelación/zonas/PDF/eliminación confirmada siguen pasando.
- Capturas de cuenta, resumen y navegación móvil en claro/oscuro a 1440/390/320 px; login adicionalmente 1024/768. Revisión visual de acceso móvil oscuro, cuenta escritorio claro/móvil oscuro y resumen/navegación móvil. Iconos cargados y sin desbordamiento horizontal. Cero errores JavaScript.
- `check_theme_ui.py` aprobada: límites 09:00/21:00, transición sin recarga, selección temporal, suspensión, pestañas, almacenamiento y dos zonas horarias. No se modificó `theme.js`.
- Ruff y `collectstatic` correctos; no nuevas dependencias ni migraciones. Base QA y medios temporales aislados, sin cambios a registros operativos. No se arrancó entrenamiento ni cambió el modelo.

Interfaz: `templates/base.html`, `templates/partials/account.html`, `templates/partials/icon.html`, `templates/accounts/login.html`, `templates/operations/dashboard.html`, `static/css/workspace.css`, `static/js/app.js`, `static/img/workspace-icons.svg`. Pruebas: `accounts/tests/test_account_ui.py`, `scripts/check_video_ui.py`. Iconos Lucide locales con licencia ISC documentada en [DEPENDENCIAS](../../docs/DEPENDENCIAS.md).

Evidencia reproducible y límites: [VALIDACION](../../docs/VALIDACION.md). Capturas/reportes locales en `runtime/ui/`, fuera de Git. Sin validación de campo, usabilidad con mayores, medición de precisión YOLO ni certificación WCAG; navegador probado Edge actual con Popover nativo.
