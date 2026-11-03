# Especificaciones de ParkVision IA

Índice creado el 10 de octubre de 2026. Complementa la documentación existente; no sustituye los incrementos históricos ni crea apps Django nuevas. Método: [SDD](../docs/METODO_SDD.md).

| Spec | Capacidad | Estado documental y técnico | Autorización actual |
|---|---|---|---|
| [001](001-acceso-y-tema/spec.md) | Acceso, roles, administración y tema automático | Descripción retrospectiva; evidencia histórica disponible | Documentar; sin nueva implementación |
| [002](002-videos-y-analisis/spec.md) | MP4, YOLO, reanálisis, arranque y eliminación confirmada | Prueba UI de eliminación adaptada y verificada el 10 de octubre; precisión no medida | T-002-06 autorizada y completada; sin otra implementación autorizada |
| [003](003-zonas-avisos-reportes/spec.md) | Zonas, reglas, panel de avisos, revisión y PDF | Polígonos RF-003-08 y eliminación confirmada RF-003-09 implementados/verificados | T-003-05 a T-003-12 completadas; 0010 aplicada con respaldo autorizado el 14 de octubre |
| [004](004-entrenamiento-y-evaluacion/spec.md) | CLI de entrenamiento y evaluación de precisión | CLI existente; protocolo experimental propuesto sin resultados | Documentar; ejecutar experimentos/activar pesos NO autorizado |
| [005](005-diseno-espacio-personal/spec.md) | Diseño de login/panel y espacio personal retráctil | Diseño integrado; backend/UI/horario verificados | T-005-03 autorizada y completada el 11 de octubre |
| [006](006-entradas-visitas-mp4/spec.md) | Entradas, visitas y vencimiento con reloj MP4 | Implementación autorizada y pruebas sintéticas del 14 de octubre | T-006-01 a 06 completas; migración aplicada con respaldo. Precisión/piloto y aceptación del usuario pendientes |

007: [Monitoreo de estacionamientos MP4](007-monitoreo-estacionamientos/spec.md), implementado con autorización del 17-10-2026. Evidencia en su validación.

Siguiente número libre: **012**, sujeto a revisar este índice antes de usarlo. Una spec puede afectar varios módulos; no obliga a crear una app.

Cada carpeta contiene `spec.md`, `plan.md`, `tasks.md` y `validation.md`. Las [plantillas](_templates/spec.md) son ayudas sin requisitos aprobados. No confundir los placeholders de `_templates` con pendientes de las specs reales.

Las reglas detalladas se mantienen en la spec; los manuales explican uso y operación. [TRAZABILIDAD](../docs/TRAZABILIDAD.md) relaciona los IDs con tareas, código y pruebas. [ESTADO_PROYECTO](../docs/ESTADO_PROYECTO.md) indica la fase real. Ninguna casilla autoriza por sí sola despliegue, migración operativa, commit o push.

008: [Vista cenital demostrativa de alertas](008-vista-cenital-alertas/spec.md), implementación autorizada y verificada el 20-10-2026; esquema conceptual, con límites de historial manual documentados.

009: [Estilo petróleo y verde](009-estilo-petroleo-verde/spec.md), rediseño transversal autorizado con «Dale» el 20-10-2026. Aceptación del usuario pendiente.

010: [Visitas simples dentro de Monitoreo](010-visitas-simplificadas/spec.md), autorizada con «dale» e implementada el 21-10-2026; 172 pruebas PostgreSQL y recorrido Edge aprobados, aceptación del usuario pendiente.

011: [Cámara en vivo local](011-camara-en-vivo/spec.md), propuesta documental del 27-10-2026 para una cámara Android fija, plazas y permanencia real. Sin código ni dispositivo probado; esperar cierre del cuadro comparativo e indicación de continuar sobre el alcance presentado. Red local pendiente de comprobación física. Incluye plan, tareas, matriz de validación y guía preliminar del tour posterior. Siguiente número libre: **012**.
