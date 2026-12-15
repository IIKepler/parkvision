# Monitoreo en mosaico y cámara local

## Añadir cámaras a Monitoreo · 25-11-2026

En **Monitoreo**, pulsa **Añadir cámara**, escribe la dirección en **Ingresar IP de la cámara** y pulsa **Guardar cámara**. La nueva tarjeta aparece desconectada. Pulsa **Conectar cámara** para ver su imagen. Puedes repetir el alta hasta tener cuatro cámaras. Solo administración puede añadirlas.

Puedes pegar la URL de IP Webcam, la IP con puerto o solo la IP privada. Con la IP sola se usa el puerto 8080 y la ruta /video. Cada tarjeta conserva su lugar al desconectar o recargar.

Las cuatro cámaras pueden mostrar detecciones en vivo al mismo tiempo. En la cámara 1 pulsa **Activar análisis**. En las cámaras 2 a 4, **Conectar cámara** inicia la captura y el análisis automáticamente. Cada tarjeta muestra los recuadros y conteos de personas y vehículos correspondientes a su propia imagen. Mientras espera un resultado reciente, la tarjeta adicional muestra video y «Esperando análisis». Al desconectar una cámara, las demás continúan.

YOLO comparte el tiempo de inferencia entre las cámaras activas y analiza el fotograma más reciente disponible en cada turno. La frecuencia por cámara depende del equipo y del número de señales. La configuración de plazas, permanencias y alertas sigue asociada a la cámara 1.

El mosaico se distribuye según la cantidad de cámaras guardadas y el ancho del panel. Cada celular debe ser accesible desde el equipo que ejecuta ParkVision. Una señal perdida en un canal adicional aparece como **Esperando señal** cuando caduca su última imagen.

## Análisis de la cámara principal · 18-11-2026

En Monitoreo, **Configurar cámara** permite guardar la dirección MJPEG del celular. Con la transmisión del teléfono encendida y PC/celular en la misma red local, pulsa **Conectar cámara** para ver imagen y **Activar análisis** para YOLO. Los recuadros aparecen automáticamente sobre cada fotograma analizado. **Desconectar** detiene la cámara.

La actualización aprovecha el último fotograma disponible con una sola inferencia pendiente, sin la espera anterior de medio segundo. Imagen y detecciones viajan juntas en una respuesta privada; el navegador adapta las consultas al tiempo de respuesta y descarta imágenes atrasadas. Durante la preparación del modelo, o si el resultado caduca mientras sigue llegando video, se muestra imagen sin recuadros antiguos. La frecuencia real depende del teléfono, red y equipo; el techo de envío es 20 análisis/s, no una medición de FPS alcanzados. Se conservan modelo, tamaño de entrada y reglas de ocupación.

«Procesador en vivo sin respuesta reciente» indica que el worker no está atendiendo la cámara; tener la web disponible no basta. Para futuros arranques, con el servidor anterior cerrado, usa `python manage.py runlocal` desde el entorno del proyecto para iniciar web y procesadores juntos. Si la web ya está activa y solo falta el worker, mantenimiento puede iniciar `python manage.py monitor_live_camera --resume`, que conserva la acción/sesión vigente y registra discontinuidad cuando corresponde. No ejecutes workers duplicados; el bloqueo PostgreSQL lo impide.

Los apartados siguientes conservan contexto del incremento original; los nombres de controles actuales son los indicados arriba.

Incremento 012 + 011, autorizado el 09-11-2026. Esta guía describe la implementación local; no acredita un piloto, precisión del detector ni aceptación del usuario.

## Grabaciones y visitas

- Monitoreo muestra hasta cuatro MP4 distintos por página en escritorio. En móvil pasa a una columna. «Ampliar / detalle» abre una cámara con sus controles de búsqueda, análisis y pruebas; Escape vuelve al mosaico y conserva el foco.
- «Reproducir» inicia o reutiliza el registro automático compatible con las zonas y el último análisis completado. No ejecuta YOLO en la petición ni genera análisis al abrir una pantalla. Si falta análisis o configuración, permite revisar el archivo e informa el motivo.
- Pausar detiene el reloj del MP4. Buscar revisa la grabación sin inventar tiempo observado. Los registros manuales, terminados o con geometría cambiada no se convierten ni se reemplazan automáticamente. En el detalle se puede continuar una prueba manual o crear otro registro conservando los anteriores.
- Rojo/cuadrado significa ocupado; verde/círculo significa libre estimado. Sin observación no dibuja ocupación ni disponibilidad. El contorno utiliza los polígonos configurados, incluso si son oblicuos.
- Visitas tiene su propio enlace lateral, sus formularios y su reloj MP4 independiente. Se conservan registro, salida confirmada, vencimiento, revisión, historial y reportes previos. Los enlaces antiguos con `visits=1` redirigen a esta sección.

## Métricas

Inicio distingue el resumen operativo del guardia y el panel administrativo. Guardia consulta ocupación observada, cobertura, visitas sin salida y pendientes. Administración añade usuarios/guardias activos, cola/ejecución del procesador y actividad registrada. El servidor no incluye esos datos administrativos en la respuesta del guardia.

Cada zona habilitada de estacionamiento se cuenta una vez por fuente habilitada: total = libres + ocupadas + sin observación. Ocupación = ocupadas / observadas; cobertura = observadas / configuradas. Sin observadas se muestra «Sin datos». No se suman MP4, pruebas manuales y vivo como si representaran un único instante real, ni se deduplican plazas físicas vistas por distintas cámaras sin una relación que el proyecto no tiene. MP4 muestra el último estado guardado y su cursor, no salud de conexión en vivo. Consultar métricas no avanza relojes ni crea alertas.

## Preparar el celular, paso a paso

Todavía no se ha conectado un teléfono real. No necesitas sustituir ni eliminar los MP4.

1. Mantén Android y este PC en la misma red Wi-Fi privada. Deja el teléfono fijo apuntando a las plazas de prueba.
2. En Android utiliza una aplicación que ofrezca MJPEG por HTTP en la red local. Inicia su servidor y consulta la dirección exacta que muestra; no asumas que cualquier URL de su página es la transmisión MJPEG.
3. Como administrador, abre Monitoreo → Cámara en vivo → Configurar el celular y las plazas. Escribe nombre y dirección de transmisión, guarda y pulsa «Probar imagen sin detección».
4. Dirección ilustrativa: `http://192.168.1.20:8080/video`. Es ficticia: sustitúyela por la que indique el teléfono. Solo se admiten IPv4 privadas literales de 10/8, 172.16/12 y 192.168/16, HTTP y ruta, sin redirecciones, parámetros ni credenciales en la URL. No se cambia el firewall ni se abre Internet.
5. Con imagen reciente, crea cada plaza con 3–20 puntos. Puedes pulsar sobre la imagen o introducir porcentajes por teclado. Elige si es plaza de visita y su límite (inicial 120 minutos, rango 1 minuto–7 días). Guarda. Son zonas nuevas, independientes de las de MP4.
6. Detén la prueba y pulsa «Iniciar detección en vivo». El guardia puede iniciar/detener, reconocer avisos y ajustar el límite de una plaza de visita con la detección detenida. Solo administración cambia conexión y geometría.
7. Si cambia el encuadre, detén la detección y recalibra. Se crea otra sesión al iniciar; el historial anterior conserva sus zonas y plazos.

Si la app exige autenticación HTTP básica, configura `PARKVISION_LIVE_USERNAME` y `PARKVISION_LIVE_PASSWORD` solamente en el entorno privado local y reinicia el procesador. No pegues secretos en el chat, URL o Git. HTTP local no cifra la transmisión.

## Ejecución y estados

Desde `D:\ParkVisionIA`, con PostgreSQL disponible:

```powershell
.venv\Scripts\python.exe -B manage.py runlocal
```

Abre `http://127.0.0.1:8000/acceso/`. `runlocal` coordina web, análisis MP4 y el nuevo `monitor_live_camera`. Captura e inferencia ocurren en procesos separados de Django. La cámara permanece detenida al iniciar/reiniciar el worker, hasta una acción explícita. No se descargan ni se entrenan pesos al arrancar.

Vivo tiene prioridad al finalizar el MP4 que ya se esté analizando. Los siguientes MP4 quedan en cola; la interfaz explica la espera. PostgreSQL impide workers duplicados y ejecución concurrente de inferencia entre ambos orígenes. Hay una sola cámara en vivo por instalación.

La interfaz distingue imagen reciente y detección vigente. A los 3 segundos sin muestra válida, el estado pasa a sin observación; sin imagen reciente se oculta la imagen. Confirmación: 2 segundos de detección de vehículo para ocupado y 3 de muestras válidas sin vehículo para libre estimado. Un error nunca equivale a una lista vacía válida. Las cajas y fotogramas no se guardan como historial; solo queda la última imagen en caché privada acotada, descartada al detener/caducar.

El reloj en vivo es el del servidor. Una estancia empieza con ocupación confirmada y termina con vacío confirmado, no al reconocer el aviso. Una interrupción conserva la estancia y registra incertidumbre. Si vence el plazo durante un hueco, el aviso dice «plazo desde inicio superado; continuidad por verificar». Avisos persistentes en el panel global y en Historial en vivo, sin sonido para plazos. No identifica personas, patentes ni vehículos individuales. No afirma infracción, robo o accidente.

## Datos, recuperación y límites

Migraciones aditivas `0013_live_camera` y `0014_live_request_time`. Añaden LiveCamera, LiveParkingZone, LiveSession, LiveStay, LiveEvent y LiveExpiry; los estados están en el snapshot de sesión. No convierten ni borran tablas MP4.

El 09-11-2026 se generó respaldo privado y restauración separada con `scripts/verify_monitor_migration.py --apply`: se compararon por SHA-256 27 tablas y 8.694 filas anteriores; coincidieron en la restauración, después de migrarla y después de migrar la operativa. Informe y dump excluidos de Git: `runtime/backups/increment012_20261109_214653/`. La base de recuperación se conserva; no se reemplazó la operativa por una copia.

Reversión funcional: detener cámara; deshabilitarla en su configuración y detener los procesos propios del arranque antes de volver a una versión de código compatible. Conservar las tablas nuevas y el historial. No ejecutar una migración hacia 0012 ni restaurar sobre la operativa, porque eso eliminaría registros de vivo posteriores. Una restauración completa requiere decisión explícita sobre los datos generados desde el respaldo. Los cambios de código están sin commit: no uses `git reset` ni `git clean` para revertirlos.

Fuera de alcance: RTSP/USB/WebRTC, varias cámaras vivas, visitas/entradas automáticas en vivo, grabación continua y PDF de sesiones vivas. La imagen sintética y la inferencia de humo no miden precisión. Faltan Android real, corte y reconexión Wi-Fi, maqueta/iluminación, rendimiento sostenido y usabilidad con guardias mayores. No existe piloto ni plataforma multiempresa centralizada.

Evidencia actual y pendientes: [validación 012](../specs/012-monitoreo-mosaico/validation.md).
