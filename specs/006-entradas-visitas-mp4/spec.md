# 006 Entradas y visitas sobre MP4

Incremento autorizado con «Si» y «Sigue», implementado el 14 de octubre de 2026. El usuario solicita zona de entrada, clasificación persona/vehículo, marcado manual de visita por el guardia, duración en horas o minutos y alerta al excederla usando el tiempo del MP4. La consulta sobre un futuro sitio piloto no autoriza eliminar el modo MP4 ni conectar cámaras. Respaldo, migración 0011 y reinicio autorizados explícitamente en esta entrega; ejecución registrada en validación, no inferida de la autorización.

## Alcance y actores

Administrador designa una zona existente como entrada, manteniendo rectángulos y polígonos. Administrador y guardia registran/revisan visitas sobre fuentes visibles. La clasificación describe el objeto, no identifica personas, patentes, residentes ni autorizaciones. Visita es una decisión manual, nunca una inferencia de YOLO.

## Requisitos y comportamiento aprobado

| ID | Requisito | Criterio observable |
|---|---|---|
| RF-006-01 | Designar zona como entrada | Opción separada de la regla de presencia/restricción; no altera zonas anteriores ni sus evaluaciones |
| RF-006-02 | Mostrar pasos de personas y vehículos | Zona, fuente, categoría, identificador local de seguimiento y posición HH:MM:SS del MP4; no un registro nuevo por cada fotograma |
| RF-006-03 | Marcar vehículo como visita y asignar duración | Guardia/administrador selecciona un evento de vehículo y una cantidad positiva en minutos u horas; servidor valida y audita el registro. Una persona no se marca como vehículo visitante |
| RF-006-04 | Computar vencimiento con tiempo MP4 | Vencimiento = instante de entrada en el video + duración autorizada; mostrar tiempo restante/excedido en la misma línea temporal. No usar fecha de carga, tiempo de inferencia ni hora real como sustituto |
| RF-006-05 | Alertar por visita vencida | Al superar el límite, una alerta persistente por visita en el panel superpuesto existente, visible fuera de Monitoreo con sesión abierta; identificar visita, cámara/zona, ingreso, límite y tiempo excedido |
| RNF-006-01 | Conservar seguridad y evidencia | Permisos de servidor, POST/CSRF, transacciones, deduplicación, auditoría, snapshots y compatibilidad de rutas/JSON existentes; no concluir infracción ni presencia actual a partir de un plazo vencido |

Detalles del alcance aprobado:

- Paso observado: transición del centro de una caja desde fuera hacia dentro de la zona, con seguimiento local por análisis. Si el objeto ya aparece dentro al comenzar, marcar observación inicial, no inventar un cruce anterior. Una zona por sí sola no prueba sentido físico entrada/salida; el guardia confirma el ingreso al registrar visita.
- IDs de seguimiento no son identidad permanente y pueden fragmentarse por oclusión. No unir automáticamente vehículos entre videos/cámaras o reanálisis. En casos dudosos, requiere revisión; no prometer cero duplicados con imagen real sin validación.
- Duración positiva en minutos u horas, persistida en segundos y validada contra valores no finitos o fuera del rango de almacenamiento. Registro tardío calcula desde el paso seleccionado, no desde el clic del guardia.
- Cierre manual de la visita con posición del MP4 y responsable cuando se confirma salida. No cerrar porque el objeto dejó la zona de entrada o se perdió su detección. Alerta: «Tiempo autorizado excedido; sin salida registrada. Requiere revisión», sin afirmar que el vehículo sigue dentro.
- Aviso visual sin sonido para permanencia excedida, conforme a la solicitud previa del usuario. Reconocer aviso no equivale a registrar salida. Guardar fecha real de la acción en auditoría y tiempo del MP4 en campos distintos.
- Sesión explícita de simulación por análisis, con reloj compartido autorizado en servidor. Pausa congela el reloj; reproducción lo avanza con tope al final del archivo. El reloj de inferencia no es el reloj de visitas. Cambiar de pantalla no pierde la sesión; nuevas pestañas no crean relojes divergentes. Revisar un fotograma pasado no borra avisos ni reinicia visitas. Repetir una simulación requiere una sesión nueva explícita, sin borrar la anterior ni duplicar visitas por el bucle normal del reproductor.
- Si el MP4 termina antes del plazo, mostrar fin de observación, sin inventar el vencimiento ni dar por libre el espacio. Un MP4 de 45 segundos no demuestra una visita de una hora. Un salto hacia adelante en la simulación comprueba plazos cruzados una sola vez; no retroceder su reloj persistido para deshacer alertas.
- Exportar visitas/avisos en el PDF del análisis sin cambiar la ruta existente. Mantener eliminación confirmada: la confirmación de zona/cámara debe incluir también visitas/avisos asociados y preservar el resto; no introducir borrados silenciosos ni romper RF-003-09.

## Exclusiones

RTSP, reloj de operación en vivo, reconocimiento de identidad, asociación automática de salida por otra cámara, reservas, permisos por matrícula, entrenamiento/activación de pesos, notificaciones con navegador cerrado y certificación de ocupación. No eliminar archivos, datos ni funciones MP4 por estudiar el piloto.

## Futuro piloto (consulta, no implementación)

Es técnicamente viable estudiar una cámara IP con flujo local RTSP o un canal de NVR compatible. Deben verificarse marca/modelo, protocolo y códec, permisos del recinto, acceso de red y capacidad del equipo. Hacen falta captura continua, reproducción web compatible, reconexión, credenciales protegidas, salud de cámara y reloj real independiente del tiempo MP4. Conservar MP4 como fuente de pruebas, aunque la operación use cámara en vivo. Compatibilidad, latencia y precisión no están verificadas para una cámara concreta.

[Plan](plan.md), [tareas](tasks.md), [validación](validation.md). Aceptación funcional del usuario y precisión con imágenes reales pendientes.
