# Plan 010

Autorizado con «dale» el 21-10-2026.

Contrato implementado: Monitoreo muestra Espacios/Visitas por cámara. La revisión contextual de visitas (`?visits=1&session=…`) reemplaza el reproductor de plazas por un único reproductor de revisión. SimulationSession conserva reloj y endpoints; ParkingPlayback no se avanza ni pausa al navegar. Se informa expresamente que el reloj de visitas es independiente y mover la barra del video solo inspecciona la imagen. Activar sesión sigue siendo POST. El registro/detalle usa diálogo accesible con fallback a las URLs existentes; formulario conserva confirmación humana y reloj vigente del servidor para salida.

Archivos: `operations/visit_views.py`, composición de `operations/views.py`, plantilla monitoring/base y parciales visit_hub/workspace/register_panel/detail_panel; plantillas heredadas simplificadas, CSS visits, JS visits/visit_evidence, pruebas test_visit_workspace y runner check_visit_workspace_ui.

1. Revisar specs 006/007 y contratos de parking_views, visit_views, visits.js y parking.js. Resolver convivencia explícita de relojes antes de implementar.
2. Añadir composición contextual en monitoring.html y parciales de visitas. Selección de sesión solo por acción explícita, usando endpoints POST existentes cuando sea posible. Sin duplicar reproductores activos ni handlers globales.
3. Formulario compacto de registro y salida con mejora progresiva; conservar páginas directas de respaldo. IDs técnicos en detalles. Retirar enlace lateral en base.html tras verificar nuevo acceso.
4. Probar permisos, registro duplicado, cierre, alertas y sesiones con PostgreSQL aislado; recorrido Edge de ambos roles/temas/móvil y cambios de cámara. Actualizar trazabilidad, documentación y validación.

Riesgo principal: los dos relojes existentes tienen semánticas diferentes. No acoplarlos sin requisito y pruebas específicos. Si unificar controles exige modificar persistencia o nuevas reglas, documentar ampliación antes de implementarla.

Sin borrar datos ni ejecutar reanálisis operativos como parte del rediseño. Recuperación mediante reversión del diff propio, preservando trabajo previo.
