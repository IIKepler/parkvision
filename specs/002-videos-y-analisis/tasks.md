# Tareas 002

[Spec](spec.md), [plan](plan.md). Documentación previa conservada; T-002-06 autorizada el 10 de octubre por el usuario. No se autoriza entrenamiento ni cambio de comportamiento de la aplicación.

| ID | Requisitos | Paso y archivos | Dependencia | Terminado cuando | Estado |
|---|---|---|---|---|---|
| T-002-01 | RF-002-01, RF-002-02 | Registrar biblioteca, archivo privado y roles en spec/plan | Ninguna | Validaciones, rangos y límites de códecs diferenciados | Documentada |
| T-002-02 | RF-002-03, RF-002-04, RNF-002-01 | Registrar estados, muestras y metadatos en spec/plan | T-002-01 | Reanálisis y errores no se confunden con conexión a Internet/ocupación | Documentada |
| T-002-03 | RF-002-05 | Mapear `runlocal` y pruebas en plan/validation | T-002-02 | Se identifica propiedad de procesos y bloqueo real | Documentada |
| T-002-04 | Todos los requisitos 002 | Enlazar evidencia histórica en validation/trazabilidad | T-002-03, T-002-05 | Tests existen y fechas/límites quedan explícitos | Documentada |
| T-002-05 | RF-002-06 | Registrar eliminación confirmada y sus límites en spec/plan/validation | T-002-02 | Se describe la implementación del 9 de octubre, no la protección de retiro anterior | Documentada |
| T-002-06 | RF-002-06 | Adaptar `scripts/check_video_ui.py` a confirmación y nuevo botón; comprobar cancelar, sin confirmar y eliminación con fixtures | T-002-05 y autorización de código | Suite UI termina con nuevo flujo, sin datos operativos, y resultados quedan fechados | Completada y verificada el 10 de octubre |

Registradas el 10 de octubre de 2026. La autorización posterior permite ejecutar T-002-06 con fixtures aisladas; no permite eliminar cámaras operativas. Resultados reales en [validación](validation.md).
