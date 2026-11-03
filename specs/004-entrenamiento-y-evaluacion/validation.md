# Validación 004

Inspección documental: 10 de octubre de 2026, base `089a4d6`. **Ningún entrenamiento, nueva inferencia o evaluación de precisión ejecutado en esta entrega.**

| Requisito | Evidencia | Estado y resultado |
|---|---|---|
| RF-004-01 | [test_training.py](../../operations/tests/test_training.py): `test_valid_dataset_and_fingerprint`, `test_missing_labels_and_invalid_boxes`, `test_duplicates_across_splits_and_downloads_rejected` | Evidencia histórica de 8 de octubre: fixtures sintéticos aprobados dentro de suite global. No valida dataset real |
| RF-004-02 | [train_vision.py](../../scripts/train_vision.py) y [ENTRENAMIENTO](../../docs/ENTRENAMIENTO.md) | Implementación inspeccionada; CLI documentada, entrenamiento completo y métricas propias pendientes |
| RF-004-03 | Protocolo de [spec](spec.md) y tareas T-004-02 a T-004-06 | Propuesto; sin dataset, tabla de métricas ni resultado comparativo |
| RF-004-04 | Manual existente y T-004-07 | Procedimiento documentado; activación/recuperación de candidato no ensayadas aquí |
| RNF-004-01 | `.gitignore`, script local y límites en [VISION](../../docs/VISION.md) | Inspección y rechazo sintético de descargas; no auditoría exhaustiva de red ni prueba de carga |

## Evidencia que deberá producir una ejecución autorizada

Fecha, fuentes autorizadas, versiones/hardware, hash de pesos y dataset, particiones, mapeo de clases, comando y parámetros, resultado/error, métricas por clase/escenario y errores de eventos. Guardar evidencia privada fuera de Git; aquí incluir solo síntesis no sensible y ubicación lógica.

Esperados cuantitativos: pendientes de acuerdo antes del experimento. Obtenidos: **no medidos**. No usar el resultado del MP4 de 45 segundos como precisión validada. Las 79 pruebas históricas del sistema no son un benchmark de YOLO.

Migraciones/deploy/cambio de modelo: ninguno. Aceptación del protocolo y del candidato: pendiente. [VALIDACION_SDD](../../docs/VALIDACION_SDD.md) solo acredita revisión documental.
