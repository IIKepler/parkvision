# Método SDD de ParkVision IA

Adaptación documental del 10 de octubre de 2026, autorizada por el usuario para organizar especificaciones, decisiones, estado, trazabilidad, planes y tareas. Referencia: kit docente SDD revisado el 8 de octubre. Se reutiliza su método, no sus tecnologías ni sus ejemplos de negocio.

## Alcance de esta adopción

No reconstruye la aplicación, instala herramientas, ejecuta migraciones ni autoriza una nueva función. Las specs 001 a 003 y la base de la 004 describen retrospectivamente el código existente. La evaluación experimental propuesta en 004 está pendiente de revisión y ejecución autorizada.

No se copian el AGENTS del kit, Tailwind, `core.test_settings` ni roles ajenos. Tampoco se crea una constitución duplicada: los límites del producto siguen en [AGENTS](../AGENTS.md) y [ALCANCE](ALCANCE.md).

## Dónde se guarda cada cosa

| Documento | Responsabilidad | Cuándo actualizar |
|---|---|---|
| [README](../README.md) | Entrada al proyecto e índices | Cambios de alcance o inicio |
| [ALCANCE](ALCANCE.md) | Objetivos y exclusiones generales | Cambio explícito de alcance |
| [ARQUITECTURA](ARQUITECTURA.md) | Componentes y conexiones existentes | Cambio técnico integrado |
| [Especificaciones](../specs/README.md) | Reglas y criterios por capacidad | Nueva mejora o regla modificada |
| [DECISIONES](DECISIONES.md) | Elección, motivo, fuente, alternativas y consecuencias | Decisión relevante o sustitución |
| [ESTADO_PROYECTO](ESTADO_PROYECTO.md) | Fase, autorización, pendientes y siguiente acción | Cierre, pausa o bloqueo |
| [TRAZABILIDAD](TRAZABILIDAD.md) | Requisito, tarea, implementación y prueba | Cambios en cualquiera de esas relaciones |
| [VALIDACION](VALIDACION.md) | Resultados funcionales históricos por fecha | Solo después de ejecutar comprobaciones |
| [VALIDACION_SDD](VALIDACION_SDD.md) | Coherencia de la adopción documental | Revisión de esta documentación |
| [ROADMAP](ROADMAP.md) | Ideas y prerrequisitos, sin autorización | Nuevas posibilidades o prioridades acordadas |
| [Documento para informe](PROYECTO_Y_DECISIONES_TECNICAS.md) | Síntesis, versiones y comparaciones | Nueva fotografía técnica; no sustituye specs |

## Flujo de una mejora

1. Leer estado, cambios Git y spec relacionada. Reutilizar reglas conocidas; preguntar solo por vacíos críticos.
2. Redactar o actualizar `spec.md`: problema, actores, permisos, alcance, datos, reglas y criterios observables.
3. Preparar `plan.md`: archivos reales o propuestos, contratos, riesgos, migración/recuperación si aplica y pruebas previstas.
4. Dividir en `tasks.md`: ID, requisito, dependencias, archivos, condición de terminado y estado de autorización.
5. Presentar documentos y esperar autorización del usuario para las tareas de implementación. Aprobación de una idea no equivale a permiso para publicar o modificar datos operativos.
6. Implementar únicamente lo autorizado, conservar cambios ajenos y comprobar las regresiones pertinentes.
7. Registrar ejecución real en `validation.md`, actualizar trazabilidad y estado. La aceptación funcional del usuario se registra solo cuando ocurre.

Un ajuste pequeño puede ampliar una spec vigente; no requiere duplicar los cuatro documentos en otra carpeta. Un cambio transversal o capacidad independiente puede justificar una nueva spec con el siguiente número libre.

## Identificadores y estados

Los IDs `RF-NNN-NN`, `RNF-NNN-NN` y `T-NNN-NN` se introducen el 10 de octubre de 2026. La inspección no encontró IDs individuales HU/RF/RNF previos en ALCANCE o TRAZABILIDAD; se conserva la numeración histórica de incrementos, que no es la numeración de specs. No reutilizar ni renumerar IDs para otra regla.

- **Existente, inspeccionado:** hay código; no implica una prueba ejecutada hoy.
- **Verificado históricamente:** resultado previo identificado por fecha y fuente, con sus límites.
- **Propuesto:** requisito o tarea futura, aún no implementado ni autorizado para ejecutar.
- **Bloqueado:** falta un dato o decisión concreta; documentar cuál, sin inventar la respuesta.
- **Aceptado:** requiere confirmación real del usuario; no se deduce de tests exitosos.

Las tareas marcadas como documentadas en esta adopción solo representan trabajo documental completado. No recrean fechas de implementación ni afirman aceptación retrospectiva. T-002-06 recibió autorización posterior para adaptar una prueba UI al flujo existente; su resultado se mantiene en las tareas y validación de 002. Las tareas experimentales de 004 siguen sin autorización de ejecución.

## Verificación proporcional

Para documentación: comprobar enlaces, rutas, IDs, referencias de tests, coherencia de estados y que el diff no cambie código. Para comportamiento: ejecutar las pruebas pertinentes antes/después y agregar regresiones. PostgreSQL sigue siendo obligatorio; no ejecutar dos suites que creen la misma base de prueba a la vez.

Comandos existentes de referencia, no ejecutados por aparecer aquí:

```powershell
.\.venv\Scripts\python.exe -B manage.py test accounts operations --noinput
.\.venv\Scripts\python.exe -B scripts/check_theme_ui.py
.\.venv\Scripts\python.exe -B scripts/check_video_ui.py
git diff --check
```

Las pruebas UI requieren los estáticos preparados y un entorno de prueba separado. Una migración necesita explicar compatibilidad, respaldo y recuperación en otra base; nunca reinicializar la base operativa. No guardar evidencias sensibles ni credenciales en estos documentos.
