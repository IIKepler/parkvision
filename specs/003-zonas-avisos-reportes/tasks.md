# Tareas 003

## Eliminación confirmada RF-003-09

| ID | Requisitos | Paso | Dependencia | Estado |
|---|---|---|---|---|
| T-003-10 | RF-003-09 | Documentar borrado definitivo y límites | Elección explícita del usuario | Alcance autorizado el 13 de octubre |
| T-003-11 | RF-003-09, RNF-003-01 | Vista transaccional, confirmación, auditoría y pruebas | T-003-10 | Completada; 6 pruebas nuevas aprobadas |
| T-003-12 | RF-003-09, RF-003-07 | Regresión UI/PDF, trazabilidad y resultados | T-003-11 | Completada el 14 de octubre; QA aislada, sin borrar zonas operativas |

[Spec](spec.md), [plan](plan.md). Tareas documentales del 10 de octubre; no ejecución nueva de reglas ni manipulación de alertas operativas.

| ID | Requisitos | Paso y archivos | Dependencia | Terminado cuando | Estado |
|---|---|---|---|---|---|
| T-003-01 | RF-003-01, RF-003-02, RF-003-03 | Precisar geometría, tiempos y exclusiones en spec/plan | Ninguna | Presencia no se confunde con autorización/ocupación/identidad | Documentada |
| T-003-02 | RF-003-04, RF-003-05 | Registrar avisos técnicos y overlay en spec/plan | T-003-01 | Se distinguen registro, visualización, audio, cierre y reconocimiento | Documentada |
| T-003-03 | RF-003-06, RF-003-07, RNF-003-01 | Enlazar revisión, conservación y PDF en spec/plan | T-003-02 | Roles, datos privados y límites del reporte explícitos | Documentada |
| T-003-04 | Todos los requisitos 003 | Vincular tests y evidencias en validation/trazabilidad | T-003-03 | Métodos reales identificados y brechas visibles | Documentada |

Siguiente paso: revisión documental. Eventos de visita y cámara desconectada solo figuran en [ROADMAP](../../docs/ROADMAP.md), sin tarea de implementación activa. Aceptación formal del usuario: pendiente.

## Polígonos: propuesta del 13 de octubre

| ID | Requisitos | Paso | Dependencia | Estado |
|---|---|---|---|---|
| T-003-05 | RF-003-08 | Revisar editor/motor y documentar alcance compatible | Solicitud del usuario | Documentada; implementación aprobada con «Dale» |
| T-003-06 | RF-003-08, RF-003-01, RNF-003-01 | Geometría, validación y migración aditiva; pruebas en base aislada | Aprobar T-003-05 | Completada; QA verificada y 0009 aplicada tras respaldo autorizado |
| T-003-07 | RF-003-08 | Trazado/edición por vértices y controles accesibles, conservar rectángulos | T-003-06 | Completada; escritorio/móvil/táctil verificados |
| T-003-08 | RF-003-08, RF-003-02, RF-003-06, RF-003-07 | Motor, snapshots, evidencia y PDF por forma | T-003-06 | Implementada; backend/UI/PDF verificados |
| T-003-09 | RF-003-08, RNF-003-01 | Regresiones completas, revisión visual y documentación de recuperación | T-003-07 y T-003-08 | Completada el 13 de octubre; límites de campo/restauración documentados |

T-003-13 (RF-003-10): autorizada por solicitud directa del usuario el 20-10-2026, implementar selección múltiple y borrado confirmado reutilizando RF-003-09; pruebas PostgreSQL/UI y documentación al cierre.

T-003-13 completada: implementación, 32 pruebas PostgreSQL y flujo Edge con fixtures; evidencia en validation.md al 20-10-2026. Sin datos operativos eliminados; aceptación del usuario pendiente.
