# 005 Propuesta visual y espacio personal

11 de octubre de 2026. El usuario solicitó una propuesta de login/panel y agrupar gestionar, configurar y cerrar sesión en un espacio retráctil. Tras ver la maqueta, respondió «Si» a la integración: T-005-03 autorizada. Gestionar abre usuarios/permisos y Configurar abre datos del recinto, ambos solo para administradores.

## Alcance

T-005-05, petición posterior explícita: renombrar «Mi espacio» a «Perfil» en botón, encabezado y etiquetas accesibles. No cambia acciones, roles, identificadores internos ni ubicación del tema. Los nombres anteriores en evidencias históricas describen la interfaz entonces probada.

Ajuste autorizado posterior (T-005-04): el usuario pide que solo el control claro/oscuro vuelva a su ubicación anterior, en la barra superior junto al recinto. Se retira de Mi espacio; login, horario 09:00/21:00, selección manual temporal y las demás acciones permanecen iguales.

Minimalismo funcional con controles de inspiración Fluent, conservando identidad ParkVision. Menú «Mi espacio» superpuesto, cerrado inicialmente; mantiene visible la navegación operativa. Cámaras y zonas mantienen sus entradas existentes. La maqueta previa usa ejemplos; la integración conserva los datos y formularios reales, sin añadir datos de demostración.

| ID | Requisito | Aceptación de propuesta |
|---|---|---|
| RF-005-01 | Espacio personal retráctil | Botón con texto y estado expandido; abrir sin desplazar contenido; cerrar con botón, Escape o clic fuera; Escape devuelve foco |
| RF-005-02 | Agrupar acciones por rol | Administrador ve Gestionar, Configurar y Cerrar sesión; guardia no ve las dos primeras; navegación operativa permanece separada |
| RF-005-03 | Proponer login/panel diurno y nocturno | Controles legibles y accesibles por teclado, escritorio/móvil sin desbordamiento; alertas superpuestas sin columna reservada |
| RNF-005-01 | Preservar aplicación y privacidad | Maqueta independiente con ejemplos rotulados; integración local sin CDN, nuevas dependencias, migraciones ni datos ficticios; conserva permisos, logout POST/CSRF, horario y contratos operativos |

## Contratos de la integración

Conservar logout por POST con CSRF, roles y permisos de servidor, redirección segura, límites de acceso y horario del tema con elección manual temporal. Ocultar controles no sustituye autorización. No cambiar API, procesamiento, datos, reportes ni autenticación por un cambio visual. No hay migración propuesta.

La apariencia automática de la maqueta sigue al contenedor para comparar diseños; no implementa el horario productivo. El horario existente 09:00/21:00 debe conservarse al integrar. Exactitud YOLO y validación con personas mayores no se deducen de una maqueta.

[Plan](plan.md), [tareas](tasks.md), [validación](validation.md). La aceptación de la maqueta autoriza implementar; no equivale a validación de campo ni aceptación funcional de la entrega final.
