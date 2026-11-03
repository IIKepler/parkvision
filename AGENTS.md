# ParkVision IA — instrucciones del proyecto

- Mantener el alcance y los identificadores HU/RF/RNF de docs/ALCANCE.md y docs/TRAZABILIDAD.md.
- Arquitectura local Django/PostgreSQL, sin nube, CDN ni inferencia remota. Mantener el procesador de video separado del web.
- Avanzar por incrementos funcionales; leer README y VALIDACION antes de declarar pruebas realizadas.
- No convertir una pérdida de observación en libre. Reserva y ocupación siempre separadas.
- No implementar reconocimiento facial, biometría, patentes ni identificación de intrusos por detección genérica.
- No descargar modelos al iniciar. Documentar licencias del código y pesos antes de su integración comercial.
- Preservar secretos, videos, imágenes reales, logs, bases, backups y modelos fuera de Git. No publicar sin URL/visibilidad indicadas por el usuario.
- No asignar una licencia al código propio sin consultarlo. No modificar COBIT 2019.
- Nuevas funciones requieren permisos de servidor, migraciones, pruebas relevantes contra PostgreSQL y trazabilidad actualizada. No sustituirlo silenciosamente por SQLite.
- No reportar objetivos de calidad/rendimiento como resultados medidos. Mantener pendientes y bloqueos concretos.

## Especificaciones y continuidad

- Seguir `docs/METODO_SDD.md`; leer `docs/ESTADO_PROYECTO.md` y la spec afectada en `specs/README.md` antes de cambiar una función.
- Para mejoras nuevas: requisitos y aceptación en spec, integración en plan y tareas pequeñas con dependencias. Documentar primero y esperar autorización de implementación del alcance; un roadmap o una plantilla no la conceden.
- Mantener IDs estables y enlazar requisito, tarea, código y evidencia en `docs/TRAZABILIDAD.md`. Las specs retrospectivas describen código existente, no aprobaciones previas inventadas.
- Registrar decisiones relevantes y su origen en `docs/DECISIONES.md`; actualizar estado al cerrar o pausar. Diferenciar inspección estática, pruebas históricas, ejecución actual y aceptación del usuario.
- Conservar rutas, roles y herramientas reales: `config/settings.py`, `accounts`, `operations`, CSS/JavaScript locales y PostgreSQL. No incorporar Tailwind, roles ni comandos de las plantillas de referencia sin una necesidad autorizada.
