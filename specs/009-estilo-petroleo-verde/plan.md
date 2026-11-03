# Plan 009

Autorizado por «Dale» el 20-10-2026. Implementación en `static/css/identity.css`, cargado después de los estilos existentes en `templates/base.html`; sin cambios de contratos JavaScript ni geometría de video.

1. Revisar la cascada en `static/css/app.css`, `theme.css`, `accessibility.css`, `workspace.css`, `parking.css` y `visits.css`, y los estilos incluidos en plantillas. Conservar cambios previos presentes en Git.
2. Ajustar variables y componentes compartidos; modificar `templates/base.html` y `templates/accounts/login.html` solo si la composición lo requiere. Usar recursos locales existentes.
3. Revisar pantallas de ambos roles, formularios, confirmaciones, avisos, panel Perfil, tablas y escenas de evidencia. Mantener colores semánticos y contratos JavaScript.
4. Ejecutar comprobaciones de Django y pruebas UI pertinentes según `docs/VALIDACION.md`; documentar qué se ejecutó y sus límites. Verificar escritorio/móvil, teclado y claro/oscuro.

Riesgo principal: reglas específicas sobreescriben la paleta global o reducen contraste. Mitigación: revisión visual de cada familia de pantallas y estados.

Sin cambios de base de datos. Recuperación: retirar únicamente el diff de esta implementación; nunca restablecer todo el árbol, que contiene trabajo previo.
