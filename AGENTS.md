# ParkVision IA — instrucciones del proyecto

- Mantener el alcance y los identificadores HU/RF/RNF de docs/ALCANCE.md y docs/TRAZABILIDAD.md.
- Arquitectura local Django/PostgreSQL, sin nube, CDN ni inferencia remota. Video separado del web cuando se implemente.
- Avanzar por incrementos funcionales; leer README y VALIDACION antes de declarar pruebas realizadas.
- No convertir una pérdida de observación en libre. Reserva y ocupación siempre separadas.
- No implementar reconocimiento facial, biometría, patentes ni identificación de intrusos por detección genérica.
- No descargar modelos al iniciar. Documentar licencias del código y pesos antes de su integración comercial.
- Preservar secretos, videos, imágenes reales, logs, bases, backups y modelos fuera de Git. No publicar sin URL/visibilidad indicadas por el usuario.
- No asignar una licencia al código propio sin consultarlo. No modificar COBIT 2019.
- Nuevas funciones requieren permisos de servidor, migraciones, pruebas relevantes contra PostgreSQL y trazabilidad actualizada. No sustituirlo silenciosamente por SQLite.
- No reportar objetivos de calidad/rendimiento como resultados medidos. Mantener pendientes y bloqueos concretos.
