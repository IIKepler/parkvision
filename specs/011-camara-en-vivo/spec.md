# 011 · Cámara en vivo local

## Estado vigente · 09-11-2026

Alcance aprobado con 012 mediante «Si». Implementación local disponible: cámara, plazas, sesiones/estancias, eventos y avisos propios; worker con captura/inferencia separadas, permisos, frescura, prioridad GPU y caché privada. [Validación actual](../012-monitoreo-mosaico/validation.md). Ensayo físico pendiente: el usuario aún no conoce aplicación/endpoint Android. No se declara aceptación ni precisión. Las secciones siguientes describen el origen y la propuesta previa, conservados como historia.

## Coordinación propuesta · 09-11-2026

Nueva solicitud: mejorar Monitoreo y añadir conexión de celular en vivo. [012](../012-monitoreo-mosaico/spec.md) presenta una aprobación conjunta para mosaico/visitas/cámara y reutiliza todos los RF/RNF de esta spec. Aún no hay código de vivo ni aceptación. La secuencia antigua del cuadro comparativo se sustituirá por esa aprobación; no se requiere aprobar por separado cada tarea. Se permite planificar desarrollo con fixtures mientras falta el teléfono; la prueba física continúa obligatoria antes de declarar conexión real. El origen y los límites del 27-10-2026 se conservan abajo como antecedentes. [Secuencia actual propuesta](../012-monitoreo-mosaico/tasks.md).

Fecha: 27-10-2026. Estado: propuesta documentada, sin implementación ni aceptación funcional.

## Origen y autorización

El usuario solicita una cámara Android real mirando una maqueta, dentro de Monitoreo y separada de los videos cargados; quiere configurar plazas y observar ocupación y permanencia. La red Wi-Fi común se mantiene como supuesto pendiente de verificación física; la continuidad recibida aclara «Sí, es posible que sí». Aunque en este chat se seleccionó «Sí, misma red Wi-Fi», no se considera conectividad comprobada. Autoriza la funcionalidad, con secuencia obligatoria: terminar cuadro comparativo, luego implementar cámara y finalmente ensayo guiado. Esta revisión solo documenta. Antes de código, presentar este alcance y esperar indicación de continuar tras el cuadro, conforme a [AGENTS](../../AGENTS.md) y [SDD](../../docs/METODO_SDD.md). No hace falta volver a aprobar la idea general.

## Alcance de primera versión

Una cámara fija, transmisión MJPEG por HTTP en red privada, inferencia local con pesos existentes y worker separado de Django. Android sirve para demostración; no obliga a comprar cámaras ni sustituir cámaras existentes del recinto. RTSP, USB, WebRTC, multicámara en vivo, grabación continua, reservas, registro automático de identidad, nuevas reglas de personas/entradas y PDF de sesiones en vivo quedan fuera de este incremento. Se conservan las capacidades MP4 002/003/006/007/008/010.

## Requisitos y aceptación observable

| ID | Regla y aceptación prevista |
|---|---|
| RF-011-01 | Monitoreo contiene «Videos cargados» y «Cámara en vivo». Entrar a una sección no cambia datos ni reloj de la otra. En vivo carece de búsqueda, bucle, pausa de tiempo y aceleración MP4. |
| RF-011-02 | Administrador configura nombre y endpoint local, prueba conexión, habilita/deshabilita una cámara. Guardia puede consultar, iniciar/detener monitoreo y reconocer avisos de una fuente habilitada; no cambia dirección ni geometría. Credenciales, si hacen falta, se introducen solo localmente. |
| RF-011-03 | Visor autenticado presenta fotograma reciente, fecha de recepción y estados Conectando/En vivo/Sin señal/Detenido/Error; distingue imagen disponible de detección vigente. No muestra una imagen antigua como señal actual. No requiere archivo previo. |
| RF-011-04 | Administrador delinea plazas de 3–20 vértices normalizados sobre imagen reciente, configura nombre, visita y límite; guardia solo cambia límite de plazas de visita habilitadas por formulario dedicado. Inicial: dos horas; rango de 1 minuto a 7 días. Cambio de geometría/orientación o encuadre exige detener y recalibrar, nueva revisión/sesión y conservación del historial anterior. No reutilizar polígonos MP4 automáticamente. |
| RF-011-05 | Estados por plaza: Libre estimado/Ocupado/Sin observación. Reutilizar criterio geométrico de vehículos existente y confirmación de 2 s ocupado/3 s vacío con muestras frescas consecutivas. Una respuesta válida sin cajas de vehículos puede confirmar libre; error, ausencia de inferencia o muestra caducada nunca equivalen a lista vacía válida. |
| RF-011-06 | Worker usa tiempo real del servidor, no ticks del navegador. Ocupación confirmada inicia estancia por plaza; vacío confirmado cierra. No identifica vehículo ni garantiza continuidad del mismo objeto. Se conserva inicio y último momento observado; interrupciones quedan explícitas y no cierran estancia ni afirman ocupación durante el hueco. |
| RF-011-07 | Superado el límite, aviso interno persistente único por estancia, con revisión humana y origen En vivo. Si el plazo vence sin observación, mensaje «plazo desde inicio superado; continuidad por verificar», nunca permanencia continua acreditada. Reconocer no libera la plaza. Reserva administrativa permanece separada. |
| RF-011-08 | Tras 3 s sin muestra de inferencia fresca: Sin observación; sin imagen fresca: Sin señal. Frescura se mide al recibir y terminar inferencia; resultado demasiado antiguo se descarta. Reconexión reinicia confirmaciones; no reproduce una cola atrasada. Detener/reiniciar worker o cerrar navegador conserva historial; reanudar tras parada explícita requiere acción humana. |
| RNF-011-01 | Inferencia y lectura de cámara fuera del web, sin nube ni descarga automática de pesos. Solo el worker contacta el endpoint configurado. Sesión única de cámara y exclusión de workers duplicados en PostgreSQL. Prioridad operativa explícita: cámara activa no ejecuta análisis MP4 simultáneo en GPU; trabajos MP4 quedan en cola y la interfaz explica la espera. |
| RNF-011-02 | Permisos en servidor, actor activo, POST/CSRF, auditoría de configuración/inicio/parada/revisión. Endpoint limitado a IPv4 privada literal autorizada, puerto y ruta validados; rechazar credenciales incrustadas, redirecciones, esquemas ajenos a HTTP y destinos de loopback/link-local/públicos. No proxy arbitrario de URLs del navegador. |
| RNF-011-03 | Datos estructurados persistidos en PostgreSQL; imagen más reciente en caché privada acotada, fuera de Git, reemplazada atómicamente y descartada al detener/caducar. No grabación ni almacenamiento de todos los fotogramas/cajas. Historial de estados, huecos, estancias y avisos; ninguna imagen o secreto en auditoría. |
| RNF-011-04 | Controles legibles, teclado, ambos temas y móvil; estado comunicado en texto además de color. Datos de estado e imagen incluyen secuencia/revisión; el navegador oculta contornos si no corresponden a la imagen o han caducado. |

Umbrales de 2/3 s y caducidad de 3 s son decisiones propuestas y comprobables, no rendimiento medido. Objetivo inicial de muestreo: 2 inferencias/s, priorizando el último fotograma y memoria acotada; la resolución final depende de prueba real.

## Prueba real y límites

Opción inicial: [IP Webcam, ficha del proveedor](https://play.google.com/store/apps/details?id=com.pas.webcam), que anuncia transmisión dentro de Wi-Fi sin Internet y compatibilidad MJPG. [Ejemplo de MathWorks](https://www.mathworks.com/help/matlab/supportpkg/acquire-images-from-an-ip-camera-android-app.html) documenta Start server y endpoint `/video`. La dirección efectiva debe leerse del dispositivo; no asumir IP, puerto, app instalada ni autenticación. No activar integración de nube; la ficha de la app por sí sola no verifica todo su tráfico.

Falta confirmar app instalada/compatible y endpoint del teléfono cuando corresponda conectar. La señal real se considera probada solo tras ver imagen cambiante del Android, cortar/reponer Wi-Fi y comprobar estados. La detección de juguetes no está probada: clases disponibles según evidencia histórica y código: person/car/motorcycle/bus/truck. No sustituir fallos por ocupación manual presentada como automática. Probar encuadre y luz con la maqueta; si falla, registrar el resultado y acordar otro alcance antes de entrenar o cambiar pesos.

## Fuera de esta etapa

No implementar ni iniciar ensayo ahora. El tour posterior será conversado en el chat principal, con el usuario ejecutando cada paso. [Guía preliminar](tour.md), basada en capacidades existentes y con cámara marcada pendiente.
