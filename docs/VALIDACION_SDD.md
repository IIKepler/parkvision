# Validación de la adaptación SDD

Fecha: 10 de octubre de 2026. Base: `089a4d6`, árbol limpio antes de esta edición. Registro del cierre de la adopción documental, anterior a la autorización posterior de T-002-06. Sus conteos describen esa entrega, no el diff acumulado después de modificar la prueba UI. Material docente analizado fuera del repositorio; no se importaron automáticamente instrucciones, ejemplos de roles ni tecnologías.

## Fuentes y trabajo documental

Código/configuración y tests actuales, README, alcance, arquitectura, manuales de visión/avisos/entrenamiento, validación histórica y solicitudes del usuario. Las specs 001-003 y la base de 004 se reconstruyen desde lo existente, no se presentan como contratos aprobados antes de su implementación.

| Paso documental | Resultado esperado | Estado |
|---|---|---|
| DOC-01 Inspeccionar base e inventariar requisitos | Nombres/rutas reales, sin inventar IDs previos | Realizado |
| DOC-02 Escribir specs, planes y tareas | Cuatro capacidades, existentes/propuestas separadas | Realizado |
| DOC-03 Registrar decisiones y continuidad | Fuente/estado/motivo y siguiente acción sin autorización implícita | Realizado |
| DOC-04 Relacionar requisitos y evidencia | Matriz con tests reales, fechas y brechas | Realizado |
| DOC-05 Revisar coherencia y preservación | Enlaces/IDs/tests válidos y diff solo documental | Realizado el 10 de octubre |

## Controles

| Control | Método | Resultado |
|---|---|---|
| Enlaces Markdown locales | Resolver destinos de archivos añadidos/modificados | 198 enlaces de archivo válidos en 33 documentos; sin comprobar enlaces externos ni anclas internas |
| Tablas Markdown | Comparar columnas por tabla, excluyendo bloques de código | 43 tablas sin desajustes de columnas |
| IDs y trazabilidad | Comparar definiciones de specs con matriz/tareas; rechazar referencias huérfanas | 4 specs completas, 26 requisitos, 26 filas de matriz y 20 tareas; sin IDs duplicados ni referencias huérfanas en el conjunto revisado |
| Referencias a métodos de prueba | Contrastar nombres documentados con archivos reales | 53 nombres citados encontrados en tests de accounts/operations; no implica ejecución ni cobertura total |
| Formato de diff | `git diff --check` | Código de salida 0; solo avisos de normalización CRLF/LF en TRAZABILIDAD y VALIDACION |
| Alcance de archivos | `git diff --name-only`, `git ls-files --others --exclude-standard` y `git status --short` | 7 Markdown existentes modificados y 26 nuevos; ningún cambio fuera de Markdown |

Comprobaciones ejecutadas con PowerShell, sin crear scripts ni modificar datos: resolución de destinos mediante `Test-Path`; conteo de columnas fuera de bloques cercados; extracción de IDs definidos en tablas y comparación con sus referencias; contraste de nombres `test_*` con las definiciones Python actuales. Se excluyeron los placeholders de las plantillas del inventario de requisitos. Los conteos de referencias abarcan specs, matriz, estado, roadmap y decisiones; no son una medida de cobertura funcional.

## Evidencia y límites

No se ejecutaron pruebas Django, navegador, entrenamiento o inferencia por una edición exclusivamente documental. Se referencian resultados históricos: UI/horario del 8 de octubre y backend del 9 (84 pruebas globales); no son resultados nuevos. No se actualizan versiones instaladas ni se certifica el estado de servicios. No se modifica base de datos ni esquema, por lo que no hay migración o restauración que ejecutar.

Inspección identificó una brecha de cobertura explícita: caso dedicado del vehículo exactamente a 30 s no encontrado en tests de regla restringida. Se registra en spec 003 sin afirmar defecto ni programar una corrección fuera de alcance.

La base incluye la eliminación confirmada del 9 de octubre, que sustituye la protección anterior de retiro y se recoge en RF-002-06. Al cerrar la adopción, el script `scripts/check_video_ui.py` buscaba controles antiguos y no marcaba la nueva confirmación: entonces era una discrepancia estática. La adaptación posterior autorizada y sus ejecuciones se registran en [validación 002](../specs/002-videos-y-analisis/validation.md). También se precisa que la biblioteca muestra metadatos de fuentes deshabilitadas a usuarios autenticados, aunque la entrega privada restringe su reproducción al guardia.

La aceptación del usuario de las specs y el protocolo YOLO sigue pendiente. Una validación documental no demuestra exactitud del modelo, seguridad integral, disponibilidad ni satisfacción de guardias.
