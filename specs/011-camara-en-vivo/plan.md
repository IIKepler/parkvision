# Plan 011 · propuesto

## Resolución del plan · 09-11-2026

Aprobado con 012. Archivos finales: `operations/live_transport.py`, `live_worker.py`, `live_state.py`, `live_views.py`, `monitor_live_camera`, integración `analyze_videos`/`runlocal`, modelos y migraciones 0013/0014, plantilla y JS/CSS locales. Rutas finales `/monitoreo/vivo/`; estado por plaza en JSON de LiveSession (sin tabla LiveSpaceState adicional). No cambió alcance de negocios. [Guía](../../docs/MONITOREO_MOSAICO_VIVO.md), [verificación](../012-monitoreo-mosaico/validation.md). Se conserva abajo el plan inicial; los nombres propuestos de archivos no son evidencia de archivos existentes.

Actualización de coordinación 09-11-2026: alcance técnico conservado y ejecución propuesta dentro de [012](../012-monitoreo-mosaico/plan.md), pendiente de aprobación conjunta. El árbol actual era limpio en `21582c1`; la referencia a cambios extensos en la inspección antigua es histórica. Separar prueba de lector con MJPEG sintético de ensayo Android: la primera permite modelos/worker/UI; el segundo sigue siendo requisito para cierre físico. No exigir teléfono para avanzar tareas independientes ni declarar vivo validado por pruebas simuladas.

## Evidencia de integración inspeccionada

- `VideoSource.video/size` son obligatorios; `ParkingZone.source` y `ParkingPlayback.source` dependen de VideoSource. No crear MP4 ficticio ni usar cursor_ms como reloj real.
- `operations/parking.py` declara tiempos MP4, arma cronología desde DetectionFrame y espera un análisis completo. `parking_views.control` exige duración y acepta ticks del reproductor. Conservar este contrato.
- `operations/vision.py:LocalDetector` usa pesos locales y clases existentes; `analyze_videos` procesa cada MP4 completo y mantiene bloqueo PostgreSQL. Un stream infinito dentro de `process_job` bloquearía la cola.
- `templates/operations/monitoring.html`, `operations/views.py:monitoring`, `config/urls.py`, JS/CSS locales contienen el punto real de integración. Árbol Git con cambios previos extensos; preservarlos.

## Diseño propuesto

1. Modelos aditivos en `operations/models.py`: LiveCamera (única configuración, habilitación y referencia a secreto local), LiveParkingZone (geometría/revisión/límite), LiveSession (estado deseado, generación, snapshot), LiveSpaceState/LiveStay (estado, inicio, último observado, incertidumbre), LiveEvent/LiveExpiry (transiciones/huecos/avisos y restricción única por estancia). Nombres finales se comprobarán antes de implementar. Validadores geométricos compartidos; no alterar FK de zonas MP4.
2. `operations/live_capture.py` y `live_monitor.py` nuevos: captura MJPEG acotada, última imagen y secuencia; inferencia con LocalDetector sin seguimiento de identidad; máquina de estados incremental. Captura debe seguir drenando mientras inferencia trabaja, descartando atrasados. Un supervisor controla cierre y plazos; no depender de una lectura de OpenCV que pueda bloquear indefinidamente.
3. Comando propuesto `monitor_live_camera`, proceso separado y bloqueo PostgreSQL dedicado. `runlocal.py` coordina ciclo de vida y estado; exclusión compartida de recurso de inferencia con `analyze_videos.py`. Prioridad de vivo en límites de trabajo MP4, con espera visible; no prometer preempción inmediata de análisis ya iniciado. Arranque de web no activa cámara automáticamente. Caída del worker/caché nunca deja resultados frescos aparentes.
4. `live_views.py`, `live_forms.py`, rutas bajo `/monitoreo/en-vivo/` antes de rutas por ID. Contratos propuestos: GET estado e imagen autenticados, POST configurar/probar/iniciar/detener/guardar plazas/límite/reconocer con CSRF. `probar` encola solicitud al worker, no abre cámara en web. Web sirve solo caché reciente de tamaño acotado; polling con secuencia y no-store evita una conexión web ilimitada por espectador. URLs no se entregan al guardia.
5. `templates/operations/monitoring.html` y nuevas parciales de vivo; `static/js/live_monitor.js`, CSS local compartido. Imagen, overlays y estados emparejados por secuencia. No cargar controles de cursor/manual MP4 en vivo. Editor reutiliza geometría normalizada, no lógica de reproducción.
6. `operations/notifications.py`: avisos de plazo con origen explícito y pérdida/recuperación agrupadas sin spam. Historial/auditoría estructurados. No reutilizar PDF por análisis ni evidencia cenital como si incluyeran sesiones en vivo.

## Conexión prevista

Android fijo y PC en misma Wi-Fi como supuesto por verificar físicamente; no hay conectividad probada. Ensayar IP Webcam en modo local MJPEG; obtener URL real desde teléfono y configurarla localmente. No abrir puertos de Internet, instalar nada, cambiar firewall ni levantar servicios en esta fase. No se requiere que el celular acceda al Django: el PC consume su stream. Si hay aislamiento Wi-Fi o incompatibilidad, diagnosticar antes de decidir alternativa; RTSP/USB no quedan aprobados por este plan.

## Tiempo y desconexión

Reloj monotónico para intervalos dentro del proceso y fechas UTC conscientes para persistencia/auditoría, presentación con zona del recinto. Retroceso/salto significativo del reloj o reinicio invalida confirmación y marca hueco; no reconstruir observaciones inexistentes. Cada comando lleva generación/revisión y se aplica con bloqueo transaccional; cambios de zona exigen nueva sesión. Frescura del estado también calculada en lectura web, aunque el worker haya muerto. El reloj visual puede interpolar tiempo desde inicio, siempre con etiqueta de continuidad incierta cuando corresponda.

## Migración y recuperación

Migración aditiva siguiente a 0012, sin convertir ni borrar videos, zonas, estancias o alertas existentes. Antes de aplicarla: respaldo PostgreSQL privado y comprobar restauración en base separada, comparar conteos/contenido previo y registrar evidencia. Recuperación por deshabilitación de vivo y código compatible con tablas nuevas; no revertir destructivamente ni restaurar sobre operativa sin autorización. Secretos y caché en runtime privado excluido de Git. No prometer cifrado de HTTP local: red de demostración confiable y acceso de cámara restringido.

## Riesgos y pruebas

Prioritarios: juguetes no reconocidos, encuadre movido, aislamiento Wi-Fi, imagen congelada, bloqueo de captura, saturación GPU y falsa continuidad tras corte. Secuencia de prueba: contratos/estados con reloj y detector controlados; PostgreSQL aislado; UI con señal de prueba identificada; finalmente Android y maqueta reales. Imagen idéntica no demuestra cámara congelada en una escena estática: informar salud del transporte/inferencia y registrar límite, sin inventar detector universal de congelamiento.

OpenCV documenta timeouts de apertura/lectura solo en ciertos backends; verificar soporte en la instalación real y matar/recrear capturador aislado al vencer plazo si no responde. Fuente consultada el 27-10-2026: [OpenCV video I/O](https://docs.opencv.org/5.0/main_modules/videoio_flags_base.html). Ninguna compatibilidad local se considera probada por esta consulta.
