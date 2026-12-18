# Registro de decisiones de ParkVision IA

## Presentación azul y gris · 15-11-2026

Aplicar la elección cromática del usuario mediante modern.css después de identity.css. Mantener la cascada anterior y facilitar reversión retirando esa inclusión. La capa modifica presentación compartida y ancho del panel existente. Las nuevas decisiones revisables y categorías de plaza requieren tareas funcionales adicionales de 013.

## D-024 · Ejecución autorizada y separación de vivo · 09-11-2026

Origen: «Si» del usuario al alcance conjunto 012/011. Implementación en el proyecto existente, sin dependencias nuevas. Captura MJPEG e inferencia usan subprocessos separados con colas de una imagen; Django sirve estado y última imagen privada. PostgreSQL aporta sesiones/transacciones, exclusión de workers y bloqueo compartido de inferencia. Vivo espera el MP4 activo y tiene prioridad sobre el siguiente; no se finge fallo por un MP4 en espera justificada.

Los estados de vivo se almacenan en LiveSession, no en otro modelo LiveSpaceState; rutas finales `/monitoreo/vivo/`. La geometría se valida con el módulo existente. Prueba de imagen firmada y caducable permite guardar polígonos sobre una imagen reciente aunque llegue otra entre el dibujo y el POST; no se exige que el stream deje de cambiar. Cámara detenida tras reinicio; caché privada separable con `PARKVISION_LIVE_CACHE_ROOT`. Lectura web jamás abre el stream ni importa YOLO para ejecutar inferencia.

Respaldo/restauración y comparación por contenido antes de las migraciones aditivas 0013/0014: 27 tablas, 8.694 filas previas conservadas. No se actualizan versiones, modelo ni pesos. El usuario no dispone aún de app/endpoint identificado: prueba Android y aceptación siguen pendientes. Foco de detalle retenido, controles nativos de búsqueda disponibles al ampliar, mosaico compacto con Reproducir/Pausar. [Guía](MONITOREO_MOSAICO_VIVO.md), [evidencia](../specs/012-monitoreo-mosaico/validation.md).

## D-023 · Métricas operativas y administrativas · 09-11-2026

Origen: el usuario solicita dashboards y métricas por rol con dos imágenes de referencia, manteniendo un diseño propio de cámaras y rojo/verde para ocupación. Diseño propuesto antes de aprobación: guardia con libres/ocupados/sin observación y atención pendiente; administrador con indicadores compartidos más inventario, cobertura, ocupación observada por cámara, cola, usuarios y actividad real. Ampliación de 012, no nueva plataforma ni autorización de implementación.

Fórmula propuesta explícita: ocupación sobre L+O, cobertura sobre T=L+O+D. Sin observaciones no hay porcentaje de ocupación. No sumar manual/MP4/vivo ni deducir capacidad física única desde zonas de distintas cámaras. Reutilizar polígonos y HUD reales, no los rectángulos o datos simulados de la referencia. Gráficos locales con texto equivalente; métricas de lectura sin observadores que escriban; filtrado por rol en servidor. La vigencia visual usa cursor para MP4 y recepción/inferencia fresca para vivo. No incluir disponibilidad, latencia ni sectores sin datos que los sustenten. [Contrato de métricas](../specs/012-monitoreo-mosaico/spec.md).

## D-022 · Mosaico, reproducción y visitas separadas · 09-11-2026

Origen: solicitud explícita de cuatro cámaras en pantalla y cámara del celular; aclaración «Conservar visitas aparte y activar al reproducir». Comportamiento solicitado confirmado; diseño técnico 012 + 011 propuesto, implementación pendiente de aprobación única. Sustituirá la fuente única de D-019/plan 007, el play libre por defecto/botón de inicio RF-007-10/11 y la ubicación RF-010-01/05; no borra esas decisiones ni su evidencia histórica.

Propuesta: mosaico 2×2 con detalle ampliable, play inicia/reanuda sesión automática compatible mediante POST idempotente, revisión sin tiempos opcional y Visitas como sección lateral propia. Captura Android reutiliza 011 con reloj/datos separados y prueba real obligatoria. Alternativas descartadas del plan: solo reducir CSS (el backend hoy entrega una fuente), ocultar botones sin conservar sus funciones, convertir sesiones manuales o lanzar YOLO al reproducir desde web. [Alcance, compatibilidad y riesgos](../specs/012-monitoreo-mosaico/spec.md).

La secuencia antigua vinculada al cuadro comparativo se propone sustituir por aprobación de este incremento. Compatibilidad sintética de captura permite trabajo independiente del dispositivo; el ensayo físico sigue pendiente y no se sustituye por fixtures. No se aprueban instalaciones, firewall, publicación ni entrenamiento por esta decisión documental.

## Cámara Android en vivo · propuesta 27-10-2026

Origen: solicitud del usuario y continuidad del chat principal. Preparar 011 ahora; implementar solo después del cuadro comparativo y de presentar el alcance concreto. Una cámara fija, procesamiento local separado del web, sin MP4 previo ni compra obligatoria. MJPEG HTTP local es propuesta inicial compatible documentalmente con IP Webcam; app/endpoint y conectividad física no probados. No confundir respuesta sobre posibilidad de Wi-Fi con conexión verificada.

Decisión técnica propuesta, aún no integrada: modelos aditivos para vivo, geometría compartida y reloj real; conservar contratos MP4 existentes. Alternativa descartada en el plan: MP4 ficticio o stream infinito en cola de análisis completos, porque mezcla duración/reproducción y bloquea trabajos. Prioridad GPU y desconexión se prueban antes de entrega; pérdida de observación nunca libera plaza. Detección de juguetes, latencia y aceptación requieren evidencia real. [Alcance y fuentes](../specs/011-camara-en-vivo/spec.md), [plan](../specs/011-camara-en-vivo/plan.md).

## Visitas contextuales · 21-10-2026

Solicitud de simplificar pantallas y autorización «dale» a la propuesta 010: retirar acceso lateral independiente e integrar visitas por cámara en Monitoreo. Registro/detalle en diálogo con fallback a páginas existentes; listas activas primero e historial plegado. Se mantiene SimulationSession independiente de ParkingPlayback: cada vista usa un único reproductor principal y no transforma registros manuales en ocupación. Los formularios conservan confirmación y las acciones POST. Sin migraciones ni eliminación de datos. [Spec y contrato](../specs/010-visitas-simplificadas/plan.md).

Registrado el 10 de octubre de 2026. La fecha de registro no se presenta como fecha original de cada decisión. **Observada** significa que existe en código/configuración; **solicitada** cita un pedido del usuario; **propuesta** requiere revisión. Las justificaciones técnicas derivadas del código no se atribuyen a palabras del autor.

| ID | Estado y origen | Elección y motivo | Alternativas y consecuencias | Specs |
|---|---|---|---|---|
| D-001 | Observada en AGENTS, settings y modelos; fecha original no establecida | Django/PostgreSQL local. Mantener integridad y componentes ya integrados | SQLite u otro motor exigirían revisar bloqueos y contratos; no se midió comparación de rendimiento | 001, 002, 003 |
| D-002 | Observada en `vision.py` y `runlocal.py` | Separar web e inferencia; cola y bloqueo asesor PostgreSQL | Ejecutar YOLO en una petición mezclaría responsabilidades; no añadir Redis/Celery sin necesidad medida | 002 |
| D-003 | Contexto expresado por el usuario y límite vigente de alcance | MP4 como cámaras simuladas por ausencia de sitio piloto | RTSP queda futuro; no presentar simulación como validación de terreno | 002, 003, 004 |
| D-004 | Solicitud explícita del usuario sobre alertas | Sin autorización comprobable, indicar requiere revisión; no afirmar infracción, robo, accidente o identidad | El detector genérico no acredita esos hechos; visitas/autorizaciones y cámara desconectada siguen pendientes | 003 |
| D-005 | Solicitud del usuario: retirar columna derecha | Panel superpuesto con campana, contador y cierre sin reconocer alertas | Sustituye la columna fija anterior; conserva sonidos, permisos e historial | 003 |
| D-006 | Horario 09:00/21:00 solicitado por usuario; detalle técnico observado | Hora del equipo y elección manual hasta siguiente límite | Hora del recinto/modo manual permanente serían reglas distintas; no cambiar zona horaria de registros. Aceptación específica del detalle de reloj: no consta por separado | 001 |
| D-007 | Preferencia explícita del usuario por flujo local de entrenamiento | CLI independiente; mantener pesos actuales hasta aprobación de candidato | No gestión web de entrenamiento ni activación automática; dataset real y métricas pendientes | 004 |
| D-008 | Observada en vistas de permisos y pruebas | Roles efectivos administrador/guardia, también por URL directa | No copiar ADMIN/MANAGER/RESTRICTED del kit. Un flag de superusuario no convierte a un guardia en administrador funcional | 001, 002, 003 |
| D-009 | Solicitud documental actual del usuario | Adoptar specs, decisiones, estado, matriz de requisitos y tareas pequeñas sin cambiar código | Adaptación selectiva del kit; no copiar su arquitectura ni duplicar documentos equivalentes | Todas |
| D-010 | Propuesta, no confirmada | Evaluar YOLO con particiones por origen/sesión, casos de día/noche y métricas por clase | Faltan dataset autorizado, recursos y criterios de aceptación; no elegir un porcentaje arbitrario de éxito | 004 |
| D-011 | Observada en código y VALIDACION del 9 de octubre; no se reconstruye una autorización histórica no disponible | Eliminación permanente de cámara con confirmación explícita del administrador, POST/CSRF y auditoría conservada | Sustituye el bloqueo anterior del retiro con zonas/alertas; borra sus dependencias y revisiones. Desactivar conserva datos; PDF ya descargados permanecen. UI de eliminación aún sin validación actual | 002, 003 |

## Decisiones sustituidas y cambios

D-012 (11 de octubre de 2026): agrupar gestionar, configurar y cerrar sesión en «Mi espacio», cerrado por defecto y superpuesto. Primero se autorizó una maqueta; después el usuario respondió «Si» a su integración. Gestionar = usuarios/permisos y Configurar = datos del recinto, solo para administrador. Guardia conserva tema, contraseña y salida. Roles, logout POST/CSRF y horario productivo no cambian. Alternativa: sección expansible lateral; se elige menú Popover nativo para liberar navegación sin reservar otra columna, coherente con los avisos. Estilo aprobado: minimalismo funcional con controles de inspiración Fluent, CSS e iconos locales sin framework. Spec 005, tarea T-005-03; no autoriza despliegue ni cambios de datos.

D-005 documenta la sustitución de la columna fija. D-006 documenta el paso de preferencia permanente al horario automático. D-011 registra la sustitución de la restricción anterior de retiro. Se preservan sus antecedentes en [VALIDACION](VALIDACION.md). No se renombra ni borra el historial para aparentar que el comportamiento nuevo siempre existió.

Al cambiar una decisión, añadir un nuevo ID, fecha real, fuente de aprobación, decisión reemplazada, motivo e impacto en requisitos/datos. No convertir una explicación propuesta del [documento técnico](PROYECTO_Y_DECISIONES_TECNICAS.md) en aprobación histórica.

D-013 (11 de octubre de 2026, petición explícita posterior): devolver únicamente el control de tema al lugar previo, junto al recinto en la barra superior. Sustituye solo su ubicación dentro de Mi espacio en D-012. Se conserva el resto del menú, permisos, login y regla horaria D-006. Spec 005, T-005-04; cambio exclusivo de presentación, sin impacto en datos.

## Límites que siguen vigentes

D-017 (14 de octubre de 2026): el usuario confirma marcado manual de visita por el guardia, duración en horas/minutos, alerta al superar el plazo y uso temporal del reloj del MP4. Aprueba el alcance 006 con «Si»/«Sigue» y posteriormente autoriza respaldo, migración y reinicio. La consulta sobre cámara directa se trata como viabilidad futura, no autorización para borrar MP4. Se implementan seguimiento local por análisis, ingreso/salida confirmados, sesión compartida y avisos sin sonido. No confundir posición del video con fecha real de auditoría ni autorización registrada con identidad inferida.

D-018 (14 de octubre de 2026, elección técnica dentro de 006): reutilizar ByteTrack de Ultralytics instalado y añadir `lap==0.5.13`, sin algoritmo propio, modelos ReID ni descargas. Conservar todas las cajas de detección y agregar IDs opcionales; reanálisis explícito para videos antiguos. Una sesión lógica compartida, con versión de comandos, evita relojes contradictorios entre pestañas. Alternativa descartada: tiempo real desde clic de registro o posición libre de cada reproductor, que no cumple el requisito de tiempo MP4. El reloj se limita al final y no infiere salida ni permanencia real. Precisión y rendimiento en piloto pendientes.

D-016 (13 de octubre de 2026, confirmación explícita del usuario; implementación verificada el 14): permitir eliminar definitivamente una zona y su historial mediante confirmación obligatoria de un administrador. El usuario descartó retirarla conservando el historial. Conservar cámara, MP4, detecciones, otras zonas y auditoría; borrar todas las evaluaciones y alertas de la zona elegida en una transacción, coordinada con el worker. La confirmación advierte pérdida de notas/revisiones y cambios en nuevos PDF. RF-003-09, T-003-10 a T-003-12. No autoriza borrar datos operativos como prueba ni altera la retención del resto del sistema.

D-015 (13 de octubre de 2026, aprobada con «Dale»): extender zonas con polígonos de 3 a 20 vértices ajustables para perspectiva, manteniendo modo rectangular. Se conserva centro de caja como criterio, incluido el borde, y snapshots históricos; no se usa la envolvente para evaluar el polígono. Alternativa más limitada: cuadrilátero de cuatro esquinas, que no cubre zonas con más lados. Shapely 2.1.2 valida topología y pertenencia localmente sin cargar YOLO en web; dependencia/licencias documentadas. Migración aditiva 0009: usuario autorizó explícitamente respaldo y aplicación tras QA. RF-003-08, T-003-05 a T-003-09; no cambia reglas de alertas ni autoriza entrenamiento.

D-014 (11 de octubre de 2026): el usuario solicita sustituir el nombre Mi espacio por Perfil. Se actualizan nombre visible y etiquetas accesibles; se conserva la ubicación del tema D-013, acciones y permisos. T-005-05, solo textos de presentación, sin cambios en contratos ni datos.

No cambiar licencias del código propio, modificar COBIT 2019, publicar evidencia, inferir identidad ni sustituir PostgreSQL. Las licencias de dependencias y pesos requieren su revisión específica antes de distribuir. El registro de decisiones no concede permisos de despliegue o acceso a datos.


D-019 (17-10-2026, solicitud directa): rediseño cálido y azul sobrio con tipografía de 18 px, botones explícitos y navegación por tareas para personas mayores. Una fuente por vez reduce concentración de controles. Se mantiene la arquitectura y los módulos existentes. 41 polígonos trazados sobre fotogramas privados; no clasificar visitas por apariencia.

D-020 (17-10-2026, implementación del alcance autorizado 007): separar sesiones automáticas de plazas de las visitas de entrada 006. Detección usa cajas guardadas y tiempo normal, prueba manual permite escala ×60 y bucle para clips cortos. Buscar pausa y no avanza; reanudar recupera cursor. Debounce de 2/3 s, huecos desconocidos y persistencia de permanencia evitan convertir falta de observación en libre. Una alerta por permanencia, con origen y revisión humana; sin mensajes externos. Migración aditiva y respaldo restaurado en base temporal para comprobar conservación.


D-021 (17-10-2026, correcciones directas del usuario): sustituir contorno gris desconocido por aviso textual sin contorno. Normalizar plazas a un trazo verde/rojo; cajas YOLO solo en diagnóstico explícito. Mantener gestión en menú lateral, quitar duplicados del monitoreo. Conservar DOM/foco y actualizar diferencias; el efecto de recarga observado provenía de redibujos, reconstrucción de avisos y deshabilitación de controles, no de navegación documental. La prueba de estabilidad mide esas operaciones. No cambia umbrales, permisos ni datos operativos.

## 20-10-2026 · Imágenes demostrativas de alertas (008)

Origen: solicitud del usuario de vistas satelitales demostrativas y «Sí» tras presentar alcance. Decisión: dibujo SVG determinista local con estados del MP4 y snapshots existentes, cubiertas omitidas en los símbolos y distribución conceptual uniforme. Mantiene arquitectura sin inferencia remota. No se usa imagen generativa como prueba ni se inventan interiores. Alternativa de reconstrucción métrica exige calibración que hoy no existe. Reloj manual carece de historial suficiente: no verificable. Sin migración; límite y evidencia en spec/validation 008.

## 20-10-2026 · Límite de visitas en minutos/horas

Usuario solicita selector y autoriza expresamente al guardia cambiar el límite. Mantener segundos como almacenamiento y ofrecer cantidad/unidad; formulario dedicado para guardia que solo acepta duración y unidad, sin habilitar edición general de zonas. Cambio auditado y aplicado a nuevos monitoreos; snapshots anteriores conservados. Sin migración.

## 20-10-2026 · Eliminación múltiple de zonas

Origen: solicitud directa del usuario de seleccionar varias zonas y eliminarlas. Mantener permiso de administrador existente; seleccionar solo página visible, revisión por nombres y confirmación explícita. Selección firmada por actor/revisión, borrado atómico y mismo helper que el individual para conservar reglas de visitas/sesiones/auditoría. Sin migración ni eliminación de zonas operativas durante pruebas.
## Identidad petróleo y verde · 20-10-2026

Origen: referencia visual de login adjunta por el usuario y autorización «Dale» tras presentar la spec 009. Se aplica una capa CSS común local (`identity.css`) después de los módulos actuales para conservar sus disposiciones y cambios previos. Paleta petróleo/verde, campos subrayados en acceso, botones redondeados y temas claro/oscuro. Se conservan los colores semánticos de ocupación, advertencia y error. Sin nuevas dependencias ni cambios de datos. [Spec 009](../specs/009-estilo-petroleo-verde/spec.md).


## Revisión de avisos · 15-11-2026
Guardar decisiones y correcciones como AuditEvent alert_reviewed, con clave de aviso, decisión, motivo y referencia anterior. Permisos revalidados con bloqueo Installation y versión optimista. La primera revisión captura el estado anterior. Fallas conservan resolved_at y estancias conservan su salida. La revisión técnica describe decisión humana y no certifica reparación. Se conserva el esquema actual, sin migración. Historial visible desde el panel. Los PDF históricos mantienen sus formatos; la cronología de correcciones se consulta en el historial nuevo.

## Retiro operativo MP4 · 15-11-2026
El usuario prioriza borrar los videos y sus registros para ensayar con celular. Autorización explícita en conversación. Se ejecuta retiro selectivo usando el borrado existente, tras recuperación comprobada del respaldo. Se conservan auditoría, cuentas, configuración y copias privadas recuperables. Monitoreo vacío pasa a conexión MJPEG. No se eliminan todavía tablas ni migraciones históricas como parte de este retiro.

## Relevo de imagen en vivo · 15-11-2026
Guardar ventana acotada de ocho imágenes privadas para permitir terminar solicitudes simultáneas, manteniendo vigencia de tres segundos según instante de captura y autenticación por generación. Reintentar limpieza ante bloqueo transitorio de Windows. Decodificar antes de sustituir imagen visible. Un frame caducado se oculta y el estado desconocido se conserva. Tutorial retirado por solicitud explícita, términos de cámara normales y diagnóstico bajo opciones de administración.

## Fluidez de vista previa · 15-11-2026
Alinear consultas de la vista previa a los 100 ms del supervisor existente, evitando peticiones paralelas acumuladas y pausando en segundo plano. Distinguir frecuencia visual de frecuencia de inferencia. Validación de transporte/UI sintética, sin atribuir rendimiento fijo al hardware real.

## Video independiente de inferencia · 15-11-2026
La mejora previa solo resolvía la frecuencia de consulta. Ante la aclaración del usuario, publicar transporte separado del resultado del modelo mediante caché privada efímera y endpoint autenticado. Conservar las claves/semántica de evidencia analizada y vigencia de tres segundos. El video por sí mismo no actualiza reglas ni contadores. Reanudación de mantenimiento opt-in por CLI conserva las estancias y registra hueco, sin reiniciar sus tiempos.

## Inicio visual y texto mínimo · 16-11-2026
El usuario aprueba iniciar por Inicio. Usar cifras y gráficos derivados de datos existentes, con etiquetas breves, estados sin observación explícitos y controles principales accesibles. Mantener agrupación de fuentes y separación por rol. No crear series históricas o valores de rendimiento sin evidencia. La pauta de texto mínimo se extenderá a otros apartados al revisarlos.

## 16-11-2026 · Visitas manuales y contacto temporal (RF-013-11)

Usuario autoriza «Bueno, empezamos por aplicarla». Nuevas visitas operativas con reloj del servidor y duración elegida por operador sustituyen el plazo fijo de RF-013-03; se conserva la historia y límites de sesiones anteriores. Matrícula es texto manual solicitado, excepción acotada a la exclusión previa de patentes; no se reconoce automáticamente. Guardia consulta datos solo durante visita abierta vigente; vencidos/cerrados son exclusivos de administración. Se conserva contacto en tablas propias y auditoría con referencia sin PII, sin borrado por vencimiento. Se evita mezclar el reloj MP4 con vivo. Política definitiva de retención pendiente. Implementación y recuperación: VISITAS_OPERATIVAS.md.

## 16-11-2026 · Inicio sin atajos duplicados

RF-013-12/T-013-18, solicitud directa: promover visitas sin salida a tarjeta principal «Visitas en curso» y retirar del encabezado Monitoreo/Visitas/Informes. Se conserva menú lateral, API visits_open y ambos roles. Vencimiento no decrementa el contador; salida confirmada sí. Sin datos personales ni migraciones.

## 16-11-2026 · Plano espacial (RF-013-13/T-013-19)

Aprobado con «Dale, ahí la implementamos». Se elige esquema SVG local ajustable por zona viva, inspirado en la referencia, conservando contornos y snapshots. Alternativa descartada en este incremento: reconstrucción métrica automática desde una sola imagen sin calibración. Tabla aditiva independiente permite editar plano sin detener/reiniciar estancias; editar geometría mantiene bloqueo anterior. Tipo y estado se representan por separado; gris al caducar observación. Se retiran accesos Cámaras/Zonas del menú, sin borrar rutas/evidencias. Detalles, recuperación y limitaciones en MAPA_ESTACIONAMIENTO.md.

## 18-11-2026 · Textos y acceso superior de alertas (RF-013-15/T-013-21)

El usuario solicita sobre dos capturas: título «Alertas», omitir tres textos secundarios de visitas manuales y retirar el enlace lateral duplicado. Se aplica en presentación para conservar el contrato del feed e historial y los detalles de otros tipos. Fecha, evidencia y revisión siguen disponibles desde la ventana superior. Sin cambio de reglas de salida/vencimiento ni datos operativos.

## 18-11-2026 · Editor de plazas independiente (RF-013-16/T-013-22)

Usuario solicita mapa sin cámara/análisis en Plazas y elige explícitamente «Crear y editar plazas en el mapa». Se amplía LiveMapPlacement con vínculo opcional para guardar plazas sin cámara. Crear/mover/editar no genera contornos de inferencia ni observación física: convertir automáticamente coordenadas del esquema a píxeles de video atribuiría ocupación sin calibración. Las zonas existentes conservan asociación e historia; posiciones y tipos nuevos solo organizan el plano. Monitoreo conserva configuración, conexión y análisis. Las revisiones en servidor y bloqueo de edición durante guardado/recarga impiden sobrescrituras con versiones anteriores. Migración 0017 aditiva/compatible con comparación explícita de todas las columnas anteriores antes/después.

## 18-11-2026 · Cada vértice del mapa (RF-013-17/T-013-23)

El usuario pide ajustar cada vértice y quitar símbolos % de los campos. Se guarda un cuadrilátero local respecto del marco de posición/tamaño/giro; [] conserva rectángulos existentes. Esto permite perspectiva y mantiene la edición numérica/movimiento del conjunto. Mover un punto reajusta el marco y renormaliza la figura, conservando las otras esquinas. Servidor valida cuatro puntos finitos y convexos, sin cruces ni degeneración. La forma es exclusiva del plano y no modifica la geometría de YOLO. Se retiran los símbolos de las etiquetas conservando la escala existente. Migración aditiva 0018 con copia restaurada/comparada antes de aplicación.

## 18-11-2026 · Ocultar geometría numérica (RF-013-18/T-013-24)

El usuario pide que el panel mostrado en su captura no aparezca. Los cinco campos geométricos pasan a type=hidden para conservar el contrato y la edición visual sin controles numéricos visibles ni foco de teclado. Nombre/tipo y acciones permanecen. La validación de servidor y persistencia existentes se conservan. Sin migraciones ni cambios de datos operativos.

## 18-11-2026 · Fluidez con recuadros automáticos (RF-013-19/T-013-25)

Usuario solicita video más fluido con análisis activo y eliminar Ver recuadros. Se elimina espera fija de medio segundo y se usa último fotograma con una sola inferencia pendiente; máximo de despacho 20/s sin cambiar modelo/tamaño. Se muestran automáticamente las cajas del mismo fotograma analizado, usando transporte sin cajas mientras no existe análisis vigente. La entrega conjunta opcional de estado/JPEG reduce el número de peticiones autenticadas, conserva endpoints antiguos y vigencia/permisos. El navegador descuenta tiempo de respuesta y evita retrocesos. Se prefiere conservar correspondencia exacta entre imagen y detección; no se inventan posiciones entre inferencias. La mejora sintética no se presenta como FPS reales, pues la cámara estaba detenida durante la medición inicial.

## 25-11-2026 · Vista simultánea de tres cámaras

Por solicitud del usuario, Monitoreo incorpora tres vistas en el panel existente. El worker comparte el transporte MJPEG validado, con dos capturas independientes de visualización. La inferencia y la geometría de detección siguen asociadas al primer canal. El navegador obtiene fotogramas de ParkVision mediante una sesión autenticada.

25-11-2026. Por solicitud del usuario, el mosaico se construye con las cámaras guardadas. Administración puede registrar hasta cuatro de forma progresiva. La cámara principal mantiene el análisis; las tres adicionales ofrecen video.

## 08-12-2026 · Detector compartido por las cámaras activas

RF-013-22 amplía la detección a los cuatro canales. El supervisor mantiene una copia del modelo y alterna las cámaras que tienen un fotograma reciente. Cada resultado se entrega con el JPEG que se analizó y la revisión de su cámara. La captura y la presentación de los demás canales continúan cuando uno se desconecta. El esquema de datos existente permite el cambio sin migración.

## 10-12-2026 · Servicio de inferencia opcional para la presentación

Por solicitud del usuario, el supervisor en vivo admite un servidor ONNX independiente. El modo predeterminado sigue usando los pesos locales. El equipo de captura conserva acceso a la red de cámaras y envía los fotogramas al servidor autenticado. La preparación y validación preceden a la elección y activación del proveedor.

RF-013-24 / T-013-30 · 15-12-2026. Mosaico con HTTP privado por cámara en tramos de 12 s, pausa en segundo plano y respaldo individual. Se conservan las rutas JPEG y JSON y el supervisor de inferencia. Se usa HTTP incremental con la pasarela actual para evitar una solicitud por imagen.

## 16-12-2026 · RF-013-25 · Vistas del mismo recinto

Las cámaras cubren la maqueta completa. Por elección del usuario, se conserva el mayor conteo reciente por cámara. Sumar duplicaría vehículos. Si cada vista oculta un vehículo distinto, el máximo puede subestimar el total. Un falso positivo puede elevarlo. La métrica es independiente de las plazas ocupadas.

## 16-12-2026 · RF-013-26 · Inferencia en navegador

El usuario eligió una sola pestaña visible para procesar las señales, sin conmutación automática al servidor. Activación local primero. La fase en AWS queda pendiente por decisión de mantener apagado el laboratorio. Se prioriza descargar cómputo del servidor con el costo de depender de un navegador activo y enviar imágenes para inferencia.

Para ahorrar tráfico sin reducir la resolución ni la frecuencia de análisis, el mosaico reutiliza la imagen exacta del turno en la pestaña que ejecuta YOLO. La otra pestaña recibe el JPEG completo. El usuario prefirió una sola casilla Vertical por cámara. Se aplica un giro a la derecha si la toma sigue apaisada después de leer la orientación del JPEG.

El video sigue la captura más reciente para evitar que se detenga mientras YOLO analiza. Las cajas quedan asociadas a su imagen y los conteos siguen la vigencia de la observación. Se conserva el máximo de una captura pendiente por cámara y la entrega privada.
