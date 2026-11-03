# Tareas 004

[Spec](spec.md), [plan](plan.md). **Solo documentación autorizada.** Todas las tareas experimentales están pendientes; usar datos o ejecutar comandos de entrenamiento necesita aprobación del alcance y fuentes.

| ID | Requisitos | Paso pequeño y destino | Depende de | Terminado cuando | Estado |
|---|---|---|---|---|---|
| T-004-01 | RF-004-01, RF-004-02, RF-004-04, RNF-004-01 | Documentar CLI y límites actuales en spec/validation | Ninguna | Existente y no verificado separados con referencias reales | Documentada, 10 de octubre |
| T-004-02 | RF-004-03, RNF-004-01 | Acordar fuentes, clases, escenarios, recursos y criterio en spec/DECISIONES | T-004-01 | Respuestas del usuario registradas, sin objetivos inventados | Pendiente de revisión |
| T-004-03 | RF-004-01, RF-004-03 | Preparar inventario y muestra anotada privados en `runtime/datasets/` | T-004-02 y autorización de datos | Etiquetas revisadas, procedencia y particiones sin fuga por sesión | No autorizada para ejecutar |
| T-004-04 | RF-004-02, RF-004-03 | Fijar línea base/mapeo y protocolo en plan | T-004-03 | Compatibilidad demostrada y adaptador, si hace falta, especificado antes del código | No autorizada para ejecutar |
| T-004-05 | RF-004-02, RNF-004-01 | Ejecutar experimento pequeño aislado en `runtime/training/` | T-004-04 y autorización de cómputo | Proceso termina o error queda registrado, sin reemplazar pesos actuales | No autorizada para ejecutar |
| T-004-06 | RF-004-03 | Entrenar/evaluar comparación acordada y registrar validation | T-004-05 | Métricas, parámetros, errores y límites reales; test reservado | No autorizada para ejecutar |
| T-004-07 | RF-004-04 | Revisar candidato y ensayar recuperación aislada | T-004-06 y decisión explícita | Comparación revisada y recuperación comprobada; activación operativa tiene autorización separada | No autorizada para ejecutar |

No se marca una tarea terminada por disponer del script. La siguiente acción segura es revisar T-004-02, no empezar a entrenar. Aceptación del usuario del protocolo/candidato: pendiente.
