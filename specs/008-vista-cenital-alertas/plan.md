# Plan 008

Estado: implementación autorizada con «Sí» e integrada el 20-10-2026. Se optó por SVG determinista y snapshots existentes; sin migración.

1. Inspeccionar contratos de PresenceAlert, ZoneEvaluation, ParkingAlert, sesión y snapshots en operations/models.py, parking.py, parking_views.py y zone_views.py. Resolver instantáneas históricas antes de escoger persistencia.
2. Preparar un servicio local de evidencia/esquema que reutilice geometría y estados temporales existentes. Si falta calibración, entregar distribución explícitamente esquemática. No proyectar cajas de cámara como coordenadas métricas.
3. Integrar video, esquema, leyenda y contexto en templates/operations/alert_detail.html y parking_alerts.html, con enlaces desde Monitoreo. Reutilizar CSS/JS locales y permisos del servidor. Evitar regenerar en polling.
4. Datos mínimos de cobertura/techado, si faltan: definirlos de forma explícita; no inferir interiores. Cualquier migración se documentará con compatibilidad y recuperación antes de aplicarse; no modificar base operativa sin alcance aprobado.
5. Pruebas backend relevantes contra PostgreSQL aislado y QA visual con datos sintéticos en móvil/escritorio, ambos temas. Registrar comandos, resultados y límites reales en validation.md.

Riesgos: perspectiva sin calibrar, detecciones incompletas, historial sin geometría suficiente, confusión de esquema con evidencia real. Mitigación: procedencia visible, estados desconocidos y fotograma original junto al esquema.
