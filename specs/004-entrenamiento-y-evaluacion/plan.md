# Plan 004

[Spec](spec.md). Propuesta de experimentación, no ejecución autorizada. Reutiliza [train_vision.py](../../scripts/train_vision.py), [ENTRENAMIENTO](../../docs/ENTRENAMIENTO.md), [VISION](../../docs/VISION.md) y pruebas existentes. No crear app de entrenamiento ni duplicar el detector.

## Trabajo previsto

| Requisito | Existente | Propuesto después de aprobación | Verificación prevista |
|---|---|---|---|
| RF-004-01 | Inspector de dataset y tests sintéticos | Inventario privado y dataset anotado/versionado | Comprobar etiquetas, clases y fuga por origen/sesión |
| RF-004-02 | Subcomandos train/validate y manifiestos | Experimento pequeño autorizado, seguido de entrenamiento acordado | Salida real, pesos, opciones y errores conservados |
| RF-004-03 | Validación de modelos compatibles; no evaluación completa de la línea base remapeada | Tabla de comparación reproducible; si hace falta mapeo COCO, especificar el adaptador antes de implementarlo | Misma partición/parámetros y correspondencia de clases explícita; casos día/noche separados |
| RF-004-04 | Cambio manual de ruta de pesos documentado | Ensayo aislado de candidato/recuperación y decisión posterior | Hash previo conservado, nuevo análisis identificado, retorno comprobado |
| RNF-004-01 | Restricciones locales del proceso y runtime ignorado | Plan de recursos y evidencia no sensible | Ninguna descarga/telemetría ni dato privado en entregable |

## Contratos y datos

Sin cambios previstos de BD, API, login, roles o reportes operativos. Las rutas `runtime/datasets/` y `runtime/training/` son destinos propuestos para experimentos, no evidencia de que exista un dataset adecuado. No ejecutar migraciones ni cambiar `.env` en esta fase.

La activación cambia `PARKVISION_MODEL_PATH` solo con autorización operativa y sin análisis activos; la recuperación restituye la ruta anterior y reinicia procesos según manual. Esto es un procedimiento a ensayar, no una restauración ya comprobada.

## Riesgos y criterios pendientes

Escenas casi idénticas entre particiones, pocas cámaras, predominio diurno, falsas etiquetas, clases incompatibles, saturación GPU y licencias. No resolverlos aumentando epochs o eligiendo métricas favorables. Si no se consiguen datos representativos, mantener resultado experimental y explicar el límite.

Comandos existentes de `check/train/validate` están en el manual. Parámetros y umbrales se fijarán al revisar datos/recursos; no se instala software ni se descarga ningún dataset por esta propuesta. [Tareas](tasks.md) explicita dependencias y puntos de autorización.
