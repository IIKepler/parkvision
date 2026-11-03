# Plan 006

Plan autorizado e implementado el 14 de octubre de 2026. Mantiene Django/PostgreSQL, inferencia local en worker separado, CSS/iconos locales, autenticación y MP4 existentes. No rediseña otras pantallas. Los pasos siguientes conservan el razonamiento de planificación; ejecución concreta en validación.

## Evidencia previa al incremento

- `operations/vision.py`: `LocalDetector.detect` utiliza `model.predict`; guarda clase, confianza y caja, sin ID de seguimiento. `process_job` abre un archivo local y requiere duración/FPS finitos. No es un adaptador de cámara continua.
- `operations/zones_engine.py`: presencia agregada de cualquier objeto por zona. No representa un vehículo único y no basta como contador de ingresos.
- `operations/notifications.py` y `static/js/notifications.js`: feed autenticado POST/CSRF, IDs por tipo, avisos visuales y audio selectivo, polling con aplicación abierta. Extender, no sustituir.
- `operations/zone_views.py`, `operations/video.py`: eliminación confirmada de dependencias protegidas; incluir nuevas relaciones y contadores explícitamente.

## Integración por etapas

1. Revisar versión instalada y APIs locales de tracking antes de elegir configuración. Evaluar ByteTrack de Ultralytics con pesos existentes y sin descargas/auto-install. Probar separación de tracker por análisis; no crear algoritmo de tracking propio. Verificar dependencias/licencias antes de añadir cualquier paquete. Guardar ID opcional en cajas conservando claves actuales; los análisis antiguos sin IDs no se reinterpretan como ingresos y requieren reanálisis explícito.
2. Añadir bandera de entrada opcional a `ParkingZone` y entidades dedicadas para evento de paso, sesión de simulación, visita y aviso de vencimiento (nombres definitivos al implementar). Datos por análisis/revisión, snapshots de nombre/contorno, tiempo MP4 y auditoría real separados. Restricciones únicas para deduplicación, estado de seguimiento y origen explícitos.
3. Extraer pasos por transición fuera/dentro con la geometría existente, sin tocar la evaluación de presencia. Probar trayectorias múltiples, primer fotograma dentro, huecos, fragmentación y reanálisis; mantener incertidumbre visible. No inferir sentido físico a partir de una sola zona.
4. Formulario accesible de visita para guardia/administrador, selector minutos/horas y listado con tiempos. Vista dedicada de simulación con reloj persistido compartido por análisis, sin cambiar la reproducción libre ordinaria de MP4. Servidor valida avance/pausa y evita que relojes de varias pestañas reescriban el tiempo. Cierre manual con responsable y posición lógica; no confiar en ocultar controles como permiso.
5. Añadir vencimientos al feed, detalle y PDF actuales. Una alerta por visita, sin tono por defecto. Navegar fuera de cámaras mantiene seguimiento del plazo; el final del archivo limita el reloj. Ajustar confirmaciones y borrado transaccional de zona/cámara para nuevas dependencias conservando otras zonas.
6. Regresiones PostgreSQL y UI en base aislada, sin alterar videos reales ni pesos. Mantener login/Perfil/tema, alertas existentes, evaluación poligonal, reportes y eliminación confirmada. Documentar aceptación del usuario por separado de pruebas sintéticas.

## Migración y recuperación

Migración aditiva `0011_entry_visits_mp4`: banderas de entrada/tracking falsas, `alerts_enabled` verdadero para conservar reglas históricas, tablas EntryEvent, SimulationSession, Visit y VisitAlert con relaciones protegidas. Probada desde 0010 en QA. Aplicación operativa autorizada específicamente tras solicitar respaldo; consultar validación para su resultado. Ante fallo, conservar base y código compatible; restaurar respaldo en otra base para evaluar recuperación. Revertir eliminando tablas nuevas perdería visitas/avisos y no es una recuperación automática. No cambiar `.env` ni reinicializar datos.

## Decisiones de implementación

- ByteTrack de Ultralytics 8.4.157, `lap==0.5.13`, sin modelo de apariencia ni descargas. Tracker nuevo por análisis, buffer aproximado de un segundo de muestras. Conservar todas las cajas originales y añadir `track_id` solo cuando existe asociación.
- `visits.py` concentra reloj, validación y visibilidad; `visit_views.py` añade rutas `/visitas/`. Bloqueo de instalación y sesión, versión optimista de comandos y una sesión activa por análisis. Evaluaciones fijadas al crear sesión; una edición de zona no cambia retrospectivamente sus eventos.
- Reloj lógico MP4 compartido: guarda posición/ancla, avanza a 1x cuando está activo y se limita al final. Polling de estado cada 2 s y feed existente observan vencimientos; no es un temporizador ejecutado por YOLO. Reproducción libre sirve para inspección, no reescribe ese reloj.
- Registro con video privado, caja del paso y confirmación manual. Caja visible solo en el instante registrado para no aparentar seguimiento vivo. Salida manual independiente de revisión del aviso.
- Visitas en PDF existente, overlay sin sonido y contadores explícitos al eliminar zona/cámara. No se borran datos como parte de la migración.

## Referencias técnicas

Documentación oficial consultada el 14 de octubre de 2026: [tracking e IDs persistentes](https://docs.ultralytics.com/modes/track) y [fuentes MP4, RTSP y webcam](https://docs.ultralytics.com/modes/predict). Demuestran capacidades de la biblioteca, no integración ya implementada ni compatibilidad de una cámara del piloto. El proyecto sigue usando pesos locales; ejemplos con descarga automática no deben copiarse.
