# 004 Entrenamiento local y evaluación de YOLO

Fecha: 10 de octubre de 2026. Base `089a4d6`. **Mixta:** describe CLI existente y propone un protocolo de evaluación aún sin ejecutar. Fuente: preferencia del usuario por entrenamiento/validación local y adopción documental SDD. Autorización actual: DOCUMENTAR; no entrenar, usar nuevos datos ni activar pesos por esta spec.

## Problema y resultado esperado

El análisis funciona con pesos preentrenados, pero no se ha medido precisión en datos propios representativos. Se necesita distinguir que el pipeline ejecute de que detecte correctamente. Resultado propuesto: comparación reproducible y honesta, con errores y límites, antes de seleccionar un modelo candidato.

## Actores, datos y exclusiones

Un responsable técnico autorizado opera la CLI local; no existe rol web de entrenador. Guardia no administra pesos desde la interfaz. Usuario decide alcance, uso de fuentes y aceptación. Videos, etiquetas, manifiestos y pesos permanecen privados en `runtime/`; el informe compartible no incluye imágenes ni datos personales sin autorización.

No se presupone cantidad mínima de videos, dataset disponible, herramienta de etiquetado instalada, mAP objetivo, plazo ni horas de GPU. Excluye reconocimiento de identidad, extracción masiva no autorizada, entrenamiento en la nube, nuevos endpoints y sustitución automática de pesos.

## Requisitos y criterios

| ID | Estado | Requisito y aceptación observable |
|---|---|---|
| RF-004-01 | Existente; probado con fixtures | Comprobar formato YOLO, clases/cajas válidas, etiquetas presentes, negativos explícitos, duplicados exactos entre particiones y rechazo de instrucciones de descarga. Dataset válido produce huella reproducible; inválido informa motivo |
| RF-004-02 | CLI existente; entrenamiento completo no verificado | Permitir `train`/`validate` con pesos locales, clases compatibles y carpetas de resultados independientes; conservar opciones/hashes/métricas del experimento. La aceptación completa exige una ejecución real autorizada, no solo `--help` |
| RF-004-03 | Propuesto; no ejecutado | Comparar modelos con clases/mapeo explícito, mismo conjunto de prueba y condiciones registradas; informar precisión, recall, mAP y errores por clase/escenario. Dividir por video/sesión y no ajustar sobre test; sin muestra de noche, declarar no evaluado de noche |
| RF-004-04 | Procedimiento documentado; ensayo pendiente | Separar candidato de modelo operativo. Activar únicamente tras revisión/autorización, conservar pesos previos y ruta de recuperación; verificar nuevo análisis sin reescribir los anteriores. No activar por mAP mayor de forma automática |
| RNF-004-01 | Límite vigente, evaluación parcial | Datos/modelos locales fuera de Git, sin descargas implícitas ni pesos no confiables; registrar recursos y programar experimentos sin comprometer el monitoreo. No publicar métricas como garantía de un sitio piloto inexistente |

## Protocolo propuesto y decisiones pendientes

1. Acordar fuentes autorizadas, clases de interés y escenarios realmente disponibles.
2. Anotar ejemplos y revisar positivos/negativos; separar por origen/sesión en train, val y test. Detectar también casi duplicados mediante revisión, no solo hashes.
3. Fijar línea base, mapeo de clases, parámetros y hardware. Pesos COCO de 80 clases no se comparan directamente con etiquetas remapeadas a cinco clases.
4. Entrenar candidato solo después de validar particiones; usar validación para ajustes y test reservado para evaluación final. Si se toman decisiones usando test repetidamente, declarar esa limitación y reservar una evaluación independiente.
5. Analizar cajas y eventos por separado: además de métricas del detector, revisar falsos avisos/omisiones en intervalos anotados. No deducir calidad de alertas únicamente del mAP.
6. Presentar resultado al usuario; decidir activación o conservar línea base. Conservar experimentos fallidos sin ocultarlos.

Antes de experimentar faltan: inventario de videos autorizados y distribución día/noche, responsable/herramienta de anotación, presupuesto de cómputo y criterios de aceptación. Los porcentajes objetivo se acuerdan antes de usar resultados para elegir un modelo. No hay bloqueo para revisar esta documentación; sí para declarar mejora real.

[Plan](plan.md), [tareas](tasks.md), [validación](validation.md), [manual existente](../../docs/ENTRENAMIENTO.md). Aceptación del protocolo: pendiente.
