# 013 Operación en vivo y simplificación del guardia

Propuesta inicial del 13 de noviembre de 2026, ampliada mediante solicitudes y aprobaciones del usuario. Las tareas visuales y correcciones de cámara ejecutadas se detallan en tasks.md y validation.md. Detección general sin zonas, adaptación de visitas vivas, turnos, SMS y demostración siguen pendientes.

## Alcance

El guardia entra en Monitoreo, consulta cámaras, registra una visita con nombre declarado y celular, confirma o descarta alertas con evidencia y genera informes. Administración configura cámaras, zonas, turnos y destinatarios de SMS. Preservar acceso, CSRF, auditoría, accesibilidad y temas.

| ID | Regla y aceptación |
|---|---|
| RF-013-01 | Flujo del guardia centrado en Monitoreo, ficha de visita, revisión contextual y exportación. Sin configuración técnica en el recorrido operativo. |
| RF-013-02 | Administración agrega progresivamente cámaras por IP de celular mediante MJPEG local, hasta cuatro fuentes configuradas. Cada cámara tiene nombre, endpoint privado, habilitación, prueba de conexión, zonas y estado propios. Se puede empezar con una y agregar las restantes. Rechazar la quinta en servidor, incluso ante altas concurrentes. Cada canal mantiene captura, huecos y recuperación independientes. El objetivo de cuatro canales simultáneos requiere ensayo de inferencia en el equipo disponible. Direcciones y compatibilidad se prueban por dispositivo. |
| RF-013-03 | Cada visita nueva tiene plazo fijo de 7.200 s en servidor. Rechazar su alteración por petición manipulada. Contacto manual por estancia, etiqueta nombre declarado, límites de texto y teléfono internacional. Completar ficha conserva el inicio confirmado. |
| RF-013-04 | Turnos gestionados en ParkVision, con guardia, inicio y fin. Administración elige destinatario de SMS entre guardia de turno, por defecto, y autor del registro. Resolver huecos y superposición de turnos expresamente antes de habilitar envíos reales. |
| RF-013-05 | Al alcanzar 7.200 s, persistir alerta y solicitud de SMS deduplicada. Registrar destinatario autorizado y estado de envío. Una solicitud aceptada por proveedor no demuestra recepción en el teléfono. Reintentos y fallos requieren trazabilidad. Configuración real del proveedor y costo pendientes. |
| RF-013-06 | Borrado definitivo autorizado por el usuario de MP4 y sus zonas, detecciones, análisis, evaluaciones, sesiones, visitas y alertas dependientes. Mantener datos ajenos a esos videos y auditoría general. Inventario y recuperación comprobada antes de la operación. |
| RF-013-07 | Retirar código MP4 que quede sin uso mediante mapa de dependencias. Eliminar por grupos comprobables, conservando las migraciones históricas necesarias para reconstruir y actualizar esquemas. |
| RF-013-08 | Desconocido conserva hueco e inicio, exige revisión de continuidad y no acredita salida. Vencimiento administrativo y evidencia de permanencia se presentan por separado. |
| RNF-013-01 | Datos de contacto privados, sin teléfonos completos en URLs o auditoría general. Captura e inferencia fuera de peticiones Django. PostgreSQL como persistencia y coordinación. |

## Sustituciones

RF-006-03 y RF-007-12/13, y la parte editable de RF-011-04, pasan a plazo fijo para visitas nuevas. Se conserva su numeración y relato histórico. RF-012-05 y la organización de 010 se sustituyen por registro contextual desde Monitoreo. La autorización explícita de borrado sustituye la conservación operativa de historiales MP4 para los datos inventariados. El diseño vivo debe conservar sesiones previas ajenas a MP4 y sus plazos activos hasta cierre.

## Decisiones pendientes

Proveedor y presupuesto SMS, identificación de destinatario ante ausencia o solapamiento de turno y tratamiento de cambios de turno durante un reintento. Propuesta a validar: seleccionar destinatario al emitir el aviso y conservarlo durante reintentos, mostrando conflicto para resolución administrativa si el turno resulta ambiguo.

Cantidad aclarada por el usuario el 13 de noviembre: agregar progresivamente hasta cuatro celulares. El límite configurado expresa el alcance funcional. Medir la capacidad simultánea con inferencia antes de declararla validada.

Zonas aclaradas por el usuario en la misma conversación: cada cámara configura y conserva sus zonas de forma independiente. La administración define los contornos sobre la referencia de esa cámara. Una zona nueva en otra cámara se registra como independiente, aunque el ángulo sea distinto. No mostrar advertencias ni bloquear su creación por una supuesta coincidencia entre cámaras. La vinculación de una plaza física entre varias cámaras queda fuera de este incremento. Las métricas agregadas se etiquetan como zonas configuradas por cámara y no como plazas físicas únicas del recinto.

La propuesta anterior de sugerencia automática de plazas continúa pendiente. Este incremento requiere concretar su inclusión y validación antes de atribuir esa capacidad al detector de vehículos.

## Aceptación

Organización de Visitas confirmada posteriormente: sección propia para el guardia, con plazas de visitas, registro de nombre declarado/celular y consulta del plazo por estancia. Monitoreo mantiene cámaras y plazas del recinto con acceso directo a Visitas. Sustituye la propuesta de registro exclusivamente contextual de RF-013-01. Se conserva la relación fuente, plaza y estancia en servidor.

Demostración para defensa solicitada: perfil de ensayo explícito, habilitado por administración, con duración configurable en minutos y valor inicial de cinco minutos. El plazo abreviado pertenece solo a nuevas estancias de demostración y debe indicarse persistentemente en pantalla, avisos e informes. La operación real conserva 7.200 s en servidor. El perfil de demostración usa registros identificados y reloj real de ensayo, sin alterar ni reiniciar estancias operativas existentes. Evitar SMS reales desde el ensayo y mostrar el resultado simulado. Probar aislamiento entre perfiles, bloqueo de manipulación de duración operativa, vencimiento de ensayo y salida explícita del modo.

Diseño visual aprobado para probar por el usuario: azul sobrio principal, gris claro suave de día, gris carbón de noche y tarjetas claras de blanco cálido. Tipografía legible, distribución moderna, controles consistentes y ausencia de efectos decorativos intensos. Sustituye la elección cromática de 009, preservando su historia.

Tipos de plaza aclarados: residentes, visitas y accesible para personas con discapacidad. Visitas se identifica en amarillo y accesible en azul, con texto o icono además de color. El tipo es independiente del estado de ocupación. Mostrar «Libre», «Ocupada» o «Sin observación» mediante etiqueta e indicador separados del color de categoría, evitando que una plaza de visitas amarilla parezca una advertencia. La administración asigna el tipo. El plazo de visitas corresponde a la clasificación de visita. La incorporación del tipo accesible requiere cambio aditivo y compatibilidad con la clasificación actual.

Revisión aclarada por el usuario: «Descartar» registra falsa alarma con motivo breve y conserva aviso, evidencia y acceso desde historial autorizado. El guardia puede abrir avisos descartados y corregir una decisión accidental. Registrar cada decisión y corrección como acción nueva con actor, fecha, motivo y referencia a la decisión anterior. Conservar la decisión original y mostrar el estado vigente. Corrección transaccional con control de concurrencia y permisos revalidados. Confirmar, descartar o corregir no registra salida ni resuelve por sí mismo una falla técnica. Probar descarte, consulta posterior, rectificación y conservación íntegra de la evidencia.

Tamaño aclarado posteriormente: aviso flotante compacto en una esquina del contenido, sin columna lateral permanente ni pantalla completa. Mostrar resumen y dos acciones dentro de la tarjeta. Propuesta de ancho de escritorio de 320–380 px, limitada al espacio disponible en móvil, con texto legible y controles táctiles. Evidencia ampliada solo al solicitar detalle. Verificar que la posición permita seguir consultando las cámaras y que varias alertas se presenten de una en una con contador de pendientes.

Presentación aclarada por el usuario: mostrar las alertas en una ventana superpuesta, accesible desde cualquier pantalla con sesión abierta, con descripción breve, cámara/zona, fecha y evidencia disponible. Contenido desplazable y botones grandes «Confirmar alerta» y «Descartar alerta». Confirmar o descartar registra la decisión del guardia, sin cerrar la estancia ni registrar salida. Cerrar la ventana conserva el aviso pendiente. Encolar nuevas alertas sin sustituir una revisión en curso, conservar foco y ofrecer acceso por teclado. SMS permanece como canal solicitado, pendiente de proveedor, configuración y costo. La ventana funciona por sí misma durante esa transición.

Probar un guardia nuevo desde acceso hasta registro, revisión y PDF. Probar 7.199, 7.200 y 7.201 s, contacto tardío, segunda estancia sin herencia de contacto, corte y recuperación, permisos y peticiones manipuladas, cambios de turno, ausencia de destinatario, fallo y duplicación de SMS. Verificar restauración y borrado selectivo en copia PostgreSQL antes de datos operativos.

## Detección general sin plazas · propuesta 16-11-2026
RF-013-09: al pulsar Activar análisis se permite analizar una cámara aunque no existan zonas. Mostrar resumen de personas y vehículos detectados en el último resultado válido, con nombres comprensibles. La detección general no exige dibujar recuadros ni configurar estacionamientos. Mantener pesos, clases, confianza y procesamiento separado actuales. Inferencia válida sin objetos muestra cero; resultados ausentes o caducados muestran Sin observación. Los resultados visuales caducan a los tres segundos. Las plazas existentes siguen evaluándose con sus reglas; detectar una persona fuera de una regla configurada no crea alerta ni acredita identidad.
Diseño propuesto: resumen efímero por generación y secuencia de análisis en caché privada acotada. Solo publicar recuentos derivados del resultado, con captura/validez y permisos de la cámara. Inicio sin zonas crea sesión con snapshot vacío compatible. Sin migración prevista. Revisión, plan y autorización de implementación pendientes de presentar al usuario.

## Inicio visual · aprobado 16-11-2026
RF-013-10: dashboard de Inicio centrado en métricas, cifras y visualizaciones de datos existentes. Reducir párrafos a etiquetas y estados necesarios. Mostrar distribución de ocupación, cobertura, cámaras y avisos con diferencia por rol. Desconocido conserva su categoría y porcentajes sin datos se muestran sin valor. No inventar series históricas, disponibilidad o FPS. Fuentes MP4/manual, si existen en pruebas, mantienen etiqueta de origen y separación de vivo. El usuario aprobó iniciar por Inicio con Dale, iniciemos. Resto de pantallas se revisará después.

## Revisión dictada del flujo · 16-11-2026
Nuevo alcance para preparar y revisar antes de implementar. El usuario aprueba visualmente Inicio y dicta cambios adicionales.
1. Monitoreo: incorporación progresiva hasta cuatro cámaras en vivo, mosaico 2×2 de escritorio con adaptación a móvil. Retirar enlace separado Cámaras por duplicidad.
2. Visitas: reemplazar la interfaz heredada MP4 por registro manual independiente del reloj de video, con nombre declarado, teléfono y matrícula declarada del vehículo. No reconocimiento automático de matrícula. El guardia elige cantidad y unidad (minutos/horas) por visita, sin imponer un plazo fijo. El ingreso confirmado inicia temporizador del servidor en la misma sección. Registrar autor, duración e instantes. Esta nueva instrucción sustituye RF-013-03 y la decisión de plazo operativo fijo para nuevas visitas, conservando su historia y los plazos de registros ya creados. Supersede únicamente la exclusión de matrícula escrita manualmente para esta ficha, conservando las exclusiones de reconocimiento automático e identidad verificada.
3. Zonas: retirar el apartado independiente ligado a MP4. Conservar la delimitación de plazas sobre cámaras en vivo, accesible desde Monitoreo/configuración de cada cámara. Sigue siendo necesaria para conocer los espacios.
4. Alertas: retirar el recorrido MP4. Añadir aviso de posible vehículo ocupando dos plazas, con evidencia y revisión del guardia. La regla requiere diseñar pertenencia/solapamiento persistente para un mismo vehículo dentro del mismo canal, umbrales y casos de oclusión. Detectar dos plazas ocupadas no prueba que se trate de un único vehículo ni acredita infracción. La precisión real de ese evento permanece pendiente de prueba.
5. Reportes: formulario manual del guardia sobre plantilla, para completar lo ocurrido. Mantener exportación PDF según requisito previo y trazabilidad de autor/fecha. Definir campos concretos de la plantilla al preparar el incremento.
6. Historial: botón que oculte visualmente los registros antiguos conservándolos en PostgreSQL y auditoría append-only. Debe precisarse si el efecto es personal o compartido. Propuesta pendiente: ocultación personal reversible mediante corte de visualización y acceso Mostrar anteriores. No ejecutar DELETE ni alterar eventos históricos por esta acción.
Estado: cambios dictados y documentados para revisión del alcance, sin implementación de estas nuevas reglas.

## Historial y depuración · aclaración 16-11-2026
Ocultar antiguos afecta solo a la cuenta que pulse el botón, con conservación en PostgreSQL. Adicionalmente el usuario solicita retirar de la base los registros técnicos innecesarios, citando expresamente Cámara en vivo actualizada. Prioriza inicio de sesión, cierre de sesión y generación de reportes. No seguir registrando actualizaciones rutinarias de cámara como acciones de negocio en Historial.
La implementación actual protege AuditEvent con trigger BEFORE UPDATE OR DELETE. Preparar una excepción de mantenimiento delimitada, con respaldo privado/restauración comprobada, inventario por tipo e identificación exacta de filas antes de depurar. No retirar permanentemente la protección general. La operación de depuración y el botón personal son acciones distintas.
Pendiente de definir la lista completa de acciones que conservar: proponer accesos/salidas y reportes, revisiones/correcciones de alertas, registro/salida de visitas y cambios de usuarios/permisos. Estas revisiones sustentan la recuperación de un descarte accidental y no deben desaparecer por una clasificación genérica de ruido técnico. No se ha ejecutado borrado de auditoría ni cambiado el trigger en esta fase de listado.

## Privacidad de visitas · aclaración 16-11-2026
Conservar en Historial el evento de alta de visita. El usuario exige que solo administración consulte los detalles personales, incluido nombre declarado y matrícula. Extender la protección al teléfono como dato de contacto de la misma ficha. El historial general contiene referencia de visita, fecha y autor, sin valores completos de esos campos. Aplicar autorización en servidor y respuestas, no solo ocultar etiquetas en HTML.
Existe una decisión de alcance pendiente: previamente el guardia debía escribir los datos al registrar la visita. Confirmar si puede capturarlos durante el alta y luego solo consultar identificador/temporizador/estado sin recuperar los datos guardados, o si la nueva restricción se limita al Historial. Diseñar cobertura de listados, detalles, búsquedas, API, avisos y exportaciones según esa respuesta. Sin implementación ni borrado de auditoría en esta fase de listado.

## Visibilidad de contacto durante la visita · aclaración posterior 16-11-2026
Resuelve la decisión pendiente anterior: el guardia puede introducir y consultar nombre declarado, teléfono y matrícula mientras la visita esté vigente. Al alcanzar el plazo acordado, esos datos dejan de mostrarse en el área de Visitas del guardia. El detalle se conserva en la base y queda accesible en historial únicamente para administración. Esta regla sustituye la propuesta de ocultar el contacto inmediatamente después de registrar.
El vencimiento limita visibilidad y activa el aviso, sin acreditar salida física ni liberar plaza. Mantener referencia operativa, tiempos y alerta sin datos personales para que el guardia pueda revisar y confirmar salida cuando corresponda. Protección por tiempo del servidor y permiso en cada respuesta, incluidas consultas directas, búsquedas y exportaciones. La interfaz debe retirar los datos al vencer también si pierde conexión, sin guardarlos en almacenamiento persistente del navegador. El historial de auditoría general conserva solo referencia, autor e instante; el detalle administrativo recupera los campos privados de la visita con autorización. No borrar datos personales de la base por el mero vencimiento. Estado: regla dictada/documentada para el incremento pendiente.

## RF-013-11 · Visitas manuales y privacidad temporal (16-11-2026)

Implementación autorizada por «Bueno, empezamos por aplicarla», tras confirmar la visibilidad durante el plazo y la reserva administrativa posterior. Sustituye el plazo fijo de RF-013-03 para NUEVOS registros manuales; no modifica snapshots ni sesiones anteriores. Nombre declarado, teléfono y matrícula son texto ingresado manualmente, no identidad verificada ni reconocimiento automático. Cantidad y unidad elegidas por operador, sin duración prellenada; rango de 1 minuto a 7 días. El ingreso confirmado inicia reloj del servidor, independiente de cámaras y MP4.

Guardia consulta contacto solo con visita abierta y ahora < vencimiento. Al alcanzar el plazo se oculta en servidor y navegador, incluso sin conexión; administración conserva detalle histórico paginado. Se conserva aviso anónimo e ingreso hasta salida explícitamente confirmada. Cerrar/revisar aviso no es salida. Nuevas tablas aditivas; datos privados conservados sin borrado automático; política de retención definitiva pendiente de definir. Auditoría general solo referencia/autor/instante. Sin exportación de contacto ni parámetros personales en URLs; respuestas privadas no almacenables.

Aceptación: registrar sin zonas/cámara; probar 7.199/7.200/7.201 s con plazo 7.200; guardia sin datos al vencer incluso por API/enlace; administrador sí conserva detalle; salida independiente, CSRF y aislamiento de relojes. No implica completar SMS, turnos, multicámara o detección general.

## RF-013-12 · Indicador de visitas en Inicio

Autorizado por solicitud directa del usuario el 16-11-2026: tarjeta principal Visitas en curso para ambos roles, sin datos personales; cuenta visitas sin salida confirmada, incluidas vencidas pendientes de atención. Usa visits_open existente sin cambiar contrato. Retirar los atajos Monitoreo/Visitas/Informes del encabezado de Inicio, conservar navegación lateral.

## RF-013-13 · Mapa espacial en Monitoreo

Autorizado el 16-11-2026 con «Dale, ahí la implementamos» tras presentar cámara/plano, configuración administrativa y estados diferenciados. Plano cenital esquemático ajustable, no reconstrucción métrica: una plaza por zona viva habilitada, disposición inicial determinista y posiciones/tamaños/ángulos editables por administración sin alterar contornos, sesiones o evidencia. Mismo estado observado y vigencia que cámara; ante fallo/tiempo agotado pasa a sin observación. Tipo visita amarillo y accesible azul mediante distintivo separado del verde/rojo/gris de ocupación. Accesibilidad es clasificación visual declarada, no autorización ni detección automática. Guardia solo consulta. Retirar Cámaras y Zonas del menú; configuración de cámara, contornos y plano desde Monitoreo, conservando URLs históricas MP4. No dibujar espacios no configurados ni cobertura ficticia.

Datos: nueva tabla de distribución por zona con coordenadas normalizadas, tamaño, ángulo, clasificación accesible y revisión; no modifica tablas previas. Edición del plano puede hacerse durante análisis porque no cambia geometría de detección ni contadores. Editar contornos mantiene bloqueo con sesión activa. Aceptación: estados frescos/desconocidos/offline, roles/CSRF/revisión concurrente, cambios de plano sin alterar geometría/estancia, ambos temas/móvil.

## RF-013-14 · Corrección del flujo y reinicio de plazas (16-11-2026)

Usuario solicita Monitoreo centrado en cámaras/detecciones, mapa automático en Inicio cerca de métricas y sección administrativa Plazas para dibujar una sola vez, editar y eliminar. Sustituye edición manual independiente de distribución de RF-013-13, sin renumerarlo. RF-013-09/T-013-15 queda autorizado como parte de la corrección solicitada: análisis sin plazas, recuadros de personas/vehículos y resumen válido con caducidad, sin nuevas alertas por detección genérica.

«Borremos todos esos registros y empecemos de cero con eso» autoriza borrar TODAS las plazas vivas actuales, sus distribuciones, estancias/avisos y datos zonales asociados, después de respaldo restaurado. Conserva cámara/conexión, cuentas, visitas manuales, auditoría, fuentes históricas ajenas y eventos generales de cámara. Retirar la zona de snapshots de sesiones afectadas es borrado zonal expresamente autorizado, no sustitución silenciosa de evidencias. Auditoría registra conteos/IDs y operación local sin atribuirla a un usuario ficticio. Reinicio detiene análisis, no borra configuración de conexión. Futuras eliminaciones desde Plazas requieren confirmación explícita y análisis detenido.

## RF-013-15 · Textos de la ventana de alertas (18-11-2026)

Solicitud directa del usuario sobre su captura: título de ventana exactamente «Alertas», sin contador junto al título. En las alertas de visitas manuales, omitir visualmente «Registro manual», «Sin salida confirmada. Requiere revisión del guardia.» y «Visita #… · hora del servidor». Conservar título del aviso, fecha, evidencia y revisión. El contador del botón de navegación y los detalles de otros tipos de alerta se conservan. Ajuste de presentación; no cambia contratos, permisos, datos ni reglas de vencimiento/salida.

Ampliación directa en la misma sesión: retirar el enlace «Alertas» del menú lateral, conservando el acceso superior y las rutas de evidencia e historial.

## RF-013-16 · Plazas centrado en mapa espacial (18-11-2026)

Solicitud directa: Plazas muestra únicamente el plano espacial, sin vista de cámara, botones de conexión/análisis/desconexión ni formularios que exijan imagen o análisis. Reutilizar distribución automática de las plazas configuradas y permisos administrativos actuales. La estructura del plano puede consultarse con cámara detenida; ocupación sin observación vigente se muestra desconocida, sin inferir libre. Mantener conexión/configuración de cámara y análisis en Monitoreo. No crear plazas ficticias, borrar zonas ni cambiar su geometría por abrir el mapa. Alcance de creación/edición directa sobre el mapa consultado al usuario como ampliación opcional.

Ampliación explícita del usuario: «Crear y editar plazas en el mapa». Administración puede crear plazas espaciales con nombre, tipo (normal/visita/accesible), posición, tamaño y orientación; seleccionar/mover una plaza en el plano y guardar sus cambios sin cámara configurada, conectada o análisis activo. Reutilizar LiveMapPlacement con vínculo opcional a zona observada; las plazas sin vínculo tienen estado desconocido. Las zonas existentes siguen generando su plaza automáticamente hasta personalizarla. Editar el plano no modifica geometría de cámara, sesiones ni estancias. Tipo del mapa es clasificación visual, no crea reglas nuevas de alerta ni verifica autorización. Monitoreo conserva configuración/conexión/análisis. Inicio conserva consulta del mismo mapa. Escrituras solo administración activa, POST/CSRF, revisión para evitar sobrescritura concurrente, validación de límites/rotación y tipos exclusivos. GET no crea datos; sin nuevas plazas por estimación del video. Migración compatible y respaldo restaurado/comparado antes de aplicación operativa. Aceptación: crear/editar sin cámara; posiciones fuera de límites y revisiones obsoletas rechazadas; guardia consulta sin edición; desconexión conserva plano y caduca ocupación; persistencia tras recarga; móvil/escritorio.

## RF-013-17 · Ajuste de cada vértice del mapa (18-11-2026)

Solicitud directa sobre capturas: seleccionar una plaza y mover por separado sus cuatro vértices mediante puntos de arrastre, incluyendo figuras en perspectiva; conservar el movimiento completo y edición de nombre/tipo/posición/tamaño/orientación. Quitar «(%)» de posición horizontal/vertical, ancho y largo, sin alterar su escala interna. Solo administración edita; Inicio sigue en consulta. Guardar y recargar debe preservar los cuatro vértices. Rechazar cruces, puntos repetidos, degeneración y coordenadas no finitas/fuera de rango. Mantener límites del plano y de tamaño actuales, cancelación, control de revisión y caducidad de ocupación. La edición modifica únicamente el mapa, nunca la geometría de detección ni la historia. Guardar forma local normalizada en campo aditivo; los rectángulos anteriores conservan forma y orientación sin conversión destructiva. Migración con respaldo restaurado/comparado antes de aplicación operativa. Aceptación: cuatro puntos independientes, arrastre en plaza girada, teclado, guardar/recargar/cancelar, ambos temas/móvil, ausencia de símbolos % en etiquetas.

## RF-013-18 · Ocultar panel numérico del plano (18-11-2026)

Solicitud directa sobre captura: ocultar por completo los campos de posición horizontal/vertical, ancho, largo y orientación. Conservar nombre/tipo, edición mediante vértices y movimiento del conjunto, guardar y cancelar. Los valores geométricos permanecen como campos internos del formulario para conservar el contrato y validación de servidor. Sin cambios de datos, permisos ni migraciones. Aceptación: panel ausente en escritorio/móvil y sin foco de teclado; arrastre, vértices y guardado siguen funcionando.

## RF-013-19 · Análisis fluido y recuadros automáticos (18-11-2026)

Solicitud directa: mejorar fluidez con análisis activo y retirar el botón Ver recuadros; detecciones visibles automáticamente al activar análisis. Retirar la espera fija de 0,5 s entre solicitudes; procesar el último fotograma disponible, con una sola inferencia pendiente y techo de envío de 20/s, sin prometer FPS medidos. Supervisión rápida y consulta de imagen/estado a 50 ms; comprobaciones de salud acotadas para no multiplicar escrituras. Modelo, tamaño de entrada, clases/confianza y reglas de ocupación conservados. Con análisis vigente se muestran sus fotogramas con sus propias cajas; durante preparación o caducidad puede mostrarse transporte sin cajas antiguas. No superponer resultados de otro fotograma ni rebobinar a una secuencia anterior. Conservar expiración de tres segundos, permisos, desconexión y colas/cachés acotadas. Aceptación: sin botón, cajas automáticas, continuidad sintética superior al límite anterior de dos análisis/s, correspondencia imagen/cajas, ausencia de blancos entre cambios normales, caducidad y ausencia de cola de inferencia acumulada. FPS físicos dependen de hardware/cámara; el teléfono está detenido en la medición inicial, sin benchmark vivo acreditado.

RF-013-19 incluye entrega opcional conjunta de estado/JPEG del mismo snapshot para reducir esperas de transporte. GET autenticado, no-store, límite 2 MiB y omisión de imagen repetida; no altera la API de estado sin esa opción ni hace inferencia en la web.

## RF-013-20 · Tres cámaras en Monitoreo (25-11-2026)

Administración configura tres direcciones privadas de IP Webcam desde Monitoreo. Cada campo indica «Ingresar IP de la cámara». La cámara principal conserva YOLO y las plazas. Las otras dos muestran video local con controles independientes. El guardia puede ver las imágenes sin recibir las direcciones. El mosaico se adapta al ancho del panel, conserva la proporción de la imagen y señala la pérdida de señal por cámara.

## RF-013-21 · Alta progresiva de cámaras

Administración añade una cámara por vez hasta cuatro. Monitoreo muestra únicamente cámaras guardadas, incluidas las desconectadas. Las direcciones y los números existentes se conservan. El panel vacío ofrece la primera alta; con cuatro cámaras deja de ofrecerla. Validar el límite y las altas concurrentes en servidor. El mosaico distribuye las tarjetas según cantidad y ancho del panel.

## RF-013-22 · Detecciones simultáneas en vivo

Cada cámara adicional conectada muestra las detecciones de su propio fotograma y el conteo de personas y vehículos. Las cuatro pueden analizar en la misma sesión. Perder señal, desconectar o reconfigurar una cámara invalida sus resultados. La cámara principal conserva sus modos, plazas y alertas.

## RF-013-23 · Inferencia ONNX en un servidor independiente

Por solicitud del 10-12-2026, el supervisor en vivo podrá enviar el JPEG del turno a una API privada autenticada. El modelo exportado conservará sus clases, umbrales y coordenadas. Ante pérdida de la API sigue el video, caducan las observaciones y la detección se recupera al volver el servicio. El modo local sigue disponible. El ensayo se realizará sin Azure.

## RF-013-24 · Tráfico del mosaico
Conservar la caducidad, asociación imagen/detecciones, permisos y ritmo de video al reducir solicitudes. Pausar el transporte en pestañas ocultas y recuperar tras cortes.

## RF-013-25 · Vehículos visibles en la maqueta

En Inicio, solo administración ve el máximo de vehículos de una vista vigente entre cámaras que cubren toda la maqueta. Para tres vistas con 3, 3 y 3 se muestran 3. Con 2, 3 y 1 se muestran 3. Excluir personas y señales vencidas o detenidas. Mostrar cero ante una observación vacía y un guion si faltan observaciones. Explicar que es una estimación por vista, sin identificar vehículos entre cámaras.

## RF-013-26 · YOLO en el navegador

En modo navegador una pestaña autorizada y visible procesa el modelo ONNX para las cámaras en vivo. El servidor conserva captura, validación de resultados, plazas y persistencia. Sin navegador disponible caducan las observaciones. Conservar los modos local y remoto como opciones explícitas.

## RF-013-27 · Reutilización de imágenes en Monitoreo

La pestaña que analiza debe reutilizar el JPEG exacto en el mosaico y recibir solo metadatos cuando ya lo tiene. Mantener tiempos, calidad, turnos, revisión y caducidad. Otras sesiones y clientes sin caché reciben imagen completa. Validar tres canales con detección local, pérdida de caché y bytes transferidos.

## RF-013-28 · Vertical por cámara

Permitir a administración marcar Vertical por fuente detenida. Girar a la derecha solo las tomas apaisadas antes de mostrar y analizar. Conservar los JPEG verticales y el modo original por defecto. Validar persistencia, permisos, geometría y protección de zonas ya calibradas.

## RF-013-29 · Video independiente del análisis

En Monitoreo se muestra la captura vigente más reciente aunque YOLO siga analizando. Conservar una captura pendiente por cámara, actualizar conteos con la observación vigente y dibujar cajas solo en su imagen. Mantener permisos, caducidad y reutilización de JPEG cuando coincida. Verificar dos y tres canales en local con inferencia más lenta que la captura.

## RF-013-30 · Vigencia y estado de las cámaras en Inicio

Inicio muestra todas las cámaras configuradas y distingue señal, análisis y desconexión. Las métricas en vivo caducan incluso cuando la consulta queda pendiente. La pérdida de señal conserva las plazas sin observación y muestra el contador de vehículos vacío. Mantener los permisos actuales y verificar recuperación sin recargar.

## RF-013-31 · Plano de la maqueta

Con el plano de maqueta activado, Inicio y Plazas reproducen los dos lados, la circulación, la entrada y la salida del plano impreso. Se muestran exactamente A01–A07 y B01–B05. Las observaciones se asocian por nombre único de plaza calibrada y caducan como en el plano anterior. El plano conserva la edición y los datos de la distribución general.
