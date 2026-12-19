# Estado y punto de continuación

## 16-12-2026 · RF-013-26 · YOLO en navegador

Modo browser activo localmente. [Instalación, límites y paso a AWS](YOLO_NAVEGADOR.md). Edge verificado con WebGPU y WebAssembly en tres canales de prueba. Despliegue EC2 pendiente, laboratorio apagado.

## 16-12-2026 · RF-013-25

Inicio de administración muestra Vehículos visibles con el máximo vigente por cámara. Pruebas sintéticas aprobadas. Pendiente ensayo con los tres ángulos reales de la maqueta.

## Video con detecciones automáticas · 18-11-2026

RF-013-19/T-013-25 implementado: se retira Ver recuadros, se muestran automáticamente cajas del fotograma analizado y se elimina la espera fija de medio segundo entre análisis. Pendiente única, techo de despacho 20/s y actualización adaptativa; imagen/estado juntos en respuesta privada con caducidad. Modelo/tamaño/reglas conservados. 44 pruebas PostgreSQL y Edge con 12 capturas aprobados: 47 fotogramas analizados distintos en 6,009 s de fuente sintética, sin blancos/retrocesos, cajas sincronizadas y caducidad/cero comprobados. Web HTTP 200 y worker activo tras recarga --resume; cámara conservada detenida, generación 57. Sin migraciones; no se midieron FPS físicos del teléfono ni precisión YOLO. Usuario debe activar análisis para ensayo real; aceptación pendiente.

## Procesador de cámara reanudado · 18-11-2026

Usuario reportó «Procesador en vivo sin respuesta reciente». Se comprobó ausencia del bloqueo del worker: las recargas de interfaz habían dejado solo la web. Iniciado monitor_live_camera --resume en segundo plano; bloqueo PostgreSQL verificado activo. En la comprobación final la cámara está detenida por interfaz, sin imagen/inferencia vigente. La dirección guardada del teléfono responde HEAD HTTP 200 con Content-Type MJPEG, sin capturar imágenes en la prueba. Siguiente paso del usuario: Monitoreo → Conectar cámara → Activar análisis; Ver recuadros para cajas. No atribuir al HEAD recepción/decodificación ni precisión. Logs privados runtime/live-camera-20261118_195053.*.log.

## Panel numérico oculto · 18-11-2026

RF-013-18/T-013-24: se ocultan los campos de posición/tamaño/orientación; nombre y tipo siguen visibles. Edición visual por vértices y arrastre conserva guardado. QA Edge con persistencia y 12 capturas aprobado; web recargada HTTP 200, sin cámara/análisis. Sin migraciones ni cambios de datos operativos. Detalle en validación 013; aceptación visual pendiente.

## Cuatro vértices editables · 18-11-2026

RF-013-17/T-013-23 implementado por solicitud directa: cuatro tiradores independientes para dar perspectiva a la plaza, teclado, persistencia y campos de posición/tamaño sin %. Mapa y geometría de cámara siguen separados. 42 pruebas PostgreSQL y Edge con 12 capturas aprobados. Migración 0018 aplicada tras respaldo restaurado/comparado: 36 tablas/595 filas anteriores preservadas. Web recargada y editor actualizado verificado por HTTP 200, sin iniciar cámara ni análisis. Guía en MAPA_ESTACIONAMIENTO.md; aceptación visual pendiente.

## Editor de Plazas independiente de cámara · 18-11-2026

RF-013-16/T-013-22 implementado por solicitud directa y ampliación explícita «Crear y editar plazas en el mapa». Plazas permite crear, seleccionar, arrastrar y editar nombre/tipo/dimensiones/orientación sin cámara; conexión/configuración/análisis quedan en Monitoreo. Inicio conserva consulta. Las plazas independientes permanecen Sin observación. 40 pruebas PostgreSQL, QA Edge con persistencia y 12 capturas responsivas aprobados. Migración 0017 aplicada tras respaldo restaurado/comparado: 36 tablas/591 filas anteriores preservadas. Guía vigente en MAPA_ESTACIONAMIENTO.md y límites/evidencia en validación 013. Aceptación visual del usuario pendiente.

## Ventana y acceso de alertas · 18-11-2026

RF-013-15/T-013-21, dos solicitudes directas: título fijo «Alertas», sin los tres textos secundarios de visitas manuales indicados en la captura; enlace lateral Alertas retirado, acceso superior conservado. Fecha/evidencia/revisión vigentes. 25 pruebas PostgreSQL aprobadas y comprobación Edge sintética de textos/controles/navegación; estáticos preparados. Validación 013 detalla límites. Aceptación visual del usuario pendiente.

## Mapa espacial · 16-11-2026

T-013-19 implementada/verificada: Monitoreo integra cámara y plano esquemático ajustable, tipos y ocupación separados, sin observación al caducar. Configuración viva centralizada y accesos Cámaras/Zonas retirados del menú. 0016 aplicada tras respaldo restaurado: 35 tablas/551 filas previas preservadas. Combinaciones de 55 y 65 pruebas, 16 capturas Edge. Uso/límites/reversión en MAPA_ESTACIONAMIENTO.md. Aceptación visual y ensayo físico pendientes.

## Visitas operativas · 16-11-2026

T-013-17 autorizada e implementada: registro manual, plazo elegido por operador, privacidad al vencimiento y detalle histórico para administración. Migración 0015 aplicada con respaldo restaurado y comparación sin cambios de 33 tablas/536 filas. Web/worker reanudados. Validación y uso en VISITAS_OPERATIVAS.md y spec 013. Aceptación del usuario pendiente. El resto de cambios dictados de navegación/reportes/depuración continúa pendiente.

## Inicio visual · 16-11-2026

T-013-16 autorizada con «Dale, iniciemos». Dashboard de Inicio reorganizado en indicadores, distribución de ocupación y cámaras, con métricas administrativas por rol y texto mínimo. API, permisos y persistencia conservan sus contratos. La verificación y archivos están en specs/013-operacion-vivo/validation.md. El siguiente apartado a simplificar se definirá con el usuario. Detección general sin zonas y modo Demostración siguen pendientes.

## Estado vigente · 09-11-2026 · incremento 012 + 011

Implementación autorizada con «Si»: mosaico de cuatro MP4, inicio idempotente al reproducir, Visitas aparte, dashboards por rol y cámara MJPEG local con zonas/plazos propios. Se conserva Django/PostgreSQL, la identidad visual, roles/CSRF/auditoría, MP4/manual, avisos/PDF anteriores y el tema. Base de trabajo: main, commit `21582c1856b061093cdb851de57e1780fd1e1be4`, inicialmente limpio; cambios actuales sin commit ni push.

Línea base: 172 pruebas PostgreSQL. Regresión actual: 194 aprobadas; smoke de inferencia en proceso separado con pesos locales aprobado. Visitas en Edge: registro/plazo/revisión/salida, ambos roles/temas, 26 capturas sin errores JS. Mosaico/vivo: recorrido sintético final aprobado, 23 capturas a 320/390/768/1366/1440 px, ambos temas; sin errores JS ni desbordamiento. Evidencia exacta y pendientes en [validación 012](../specs/012-monitoreo-mosaico/validation.md).

Migraciones 0013/0014 aplicadas después de respaldo privado restaurado y comparado en base separada: 27 tablas/8.694 filas previas conservadas. Sin borrado de históricos. Guía y reversión: [Monitoreo en mosaico y vivo](MONITOREO_MOSAICO_VIVO.md).

Arranque local actualizado y comprobado: acceso HTTP 200 en `http://127.0.0.1:8000/acceso/`, workers MP4/vivo activos según sus bloqueos PostgreSQL. No hay migraciones de modelo sin generar. La cámara real no se inició ni se configuró con una dirección ficticia en la base operativa.

El usuario indica que aún no sabe qué aplicación o dirección usar en Android. No hay endpoint ni teléfono probado: el siguiente ensayo físico debe ser guiado, sin atribuirle éxito a las pruebas sintéticas. No entrenamiento, descarga de modelos, dependencias nuevas, firewall, cloud ni publicación. Aceptación del usuario y cierre físico pendientes. Las propuestas siguientes son historia previa, no el estado técnico actual.

## Propuesta Monitoreo en mosaico · 09-11-2026

Ampliación posterior, todavía sin aprobación de implementación: el usuario añade dashboard, métricas de libres/ocupados/monitoreo, polígonos rojos/verdes y panel administrativo distinto del guardia. RF-012-08 a 11 y RNF-012-04; tareas T-012-11 a 14. Se propone franja operativa compacta en Monitoreo y Inicio diferenciado por rol con gráfico por cámara, cobertura, cola y actividad registrada. Separar manual/MP4/vivo y tiempos; desconocido no libre; sin disponibilidad/latencia ficticias ni capacidad física deducida de zonas duplicadas. Sin cambios de código/datos ni aceptación. La aprobación única pendiente se refiere ahora al alcance ampliado 012 + 011.

Inspección local: rama main, commit `21582c1856b061093cdb851de57e1780fd1e1be4` («Mejora de HUD»), árbol limpio antes de esta revisión. Python 3.12.4 y paquetes instalados contrastados con requirements; pip check y manage.py check aprobados. Sin comprobación de conexión/versión PostgreSQL, suites funcionales nuevas, inferencia, streams ni cambios de servicios/datos. Los resultados de octubre y sus estados Git son históricos.

Usuario solicita cuatro cámaras visibles, cuadros compactos, apartado de celular en vivo y retirar selector, Visitas e Iniciar monitoreo de Monitoreo. Aclara «Conservar visitas aparte y activar al reproducir». [Spec 012](../specs/012-monitoreo-mosaico/spec.md), plan y tareas preparados para aprobación única junto con el alcance de cámara 011. No implementado. La cámara sigue sin modelos/rutas/capturador; siguiente migración existente sigue siendo 0012. No se crea otra propuesta de captura independiente.

La propuesta sustituirá la fuente única y la ubicación de Visitas, conservará contratos/historia y usará detecciones guardadas al reproducir. Nuevo trabajo de vivo con datos aditivos y worker separado; prueba Android real pendiente de dispositivo/endpoint/red, sin bloquear tareas sintéticas independientes tras aprobación. Antes de tocar operativa: respaldo privado, restauración en otra base y comparación de contenido. Siguiente paso: revisión del usuario del alcance 012 + 011; no repetir autorización de cada tarea una vez concedida, salvo bloqueo material nuevo.

Diferencias detectadas: resumen antiguo de VALIDACION todavía dice «ocupación por visión pendiente» aunque hay estimación MP4; parking.js actual dibuja relleno/etiquetas en el HUD además del trazo, a diferencia de una nota antigua. Se conserva código actual. Estos hallazgos no son regresiones nuevas ni resultados de una suite ejecutada hoy. Aceptación pendiente.

## Propuesta cámara en vivo · 27-10-2026

[Spec 011](../specs/011-camara-en-vivo/spec.md) preparada con plan, tareas, validación pendiente y guía preliminar del tour. Solicitud: una cámara Android fija real dentro de Monitoreo, separada de MP4, con plazas y permanencia. Secuencia del usuario: cuadro comparativo → cámara → ensayo conversado en chat principal. Ahora solo revisión/documentación; sin cambios funcionales, servicios, migraciones, instalación ni conexión de dispositivo. No se modifican documentos del cuadro ni diagramas .archify.

Propuesta: MJPEG HTTP local, worker separado, datos de vivo independientes del reloj MP4, caducidad y huecos explícitos. La Wi-Fi común sigue como supuesto por verificar físicamente. App y URL efectiva pendientes; juguetes no validados. No afirmar señal real ni ocupación automática de maqueta. Siguiente acción: presentar alcance; tras cerrar el cuadro, recibir indicación de continuar con 011, obtener endpoint local sin secretos por chat y comprobar compatibilidad. La autorización general de la funcionalidad ya existe; falta cumplir la secuencia y revisar esta propuesta concreta según SDD.

## Visitas integradas en Monitoreo · 21-10-2026

Spec 010 completada tras autorización «dale». Gestión por cámara en Monitoreo → Visitas, sin enlace lateral independiente ni catálogo de análisis como inicio. Formulario/detalle compactos en diálogo, visitas activas primero, historial y datos técnicos plegados; fichas en móvil. Relojes de plazas/visitas conservados e independientes. 37 pruebas focalizadas y 172 de regresión completas aprobadas en PostgreSQL; Edge con video sintético y ambos roles/temas, 26 capturas sin errores JS ni desbordamiento. [Evidencia y límites](../specs/010-visitas-simplificadas/validation.md). Sin migraciones ni datos operativos alterados. Aceptación visual del usuario pendiente.

## Identidad petróleo y verde · 20-10-2026

Ajuste posterior solicitado: acceso sin fondo nativo de autocompletado y con 14 px de margen interior; pie lateral «Todos los derechos reservados» e insignia MP4 retirada del Inicio. Prueba de acceso y comprobación Edge de autocompletado en ambos temas aprobadas; servidor web actualizado. Detalle en validación 009.

Spec 009 implementada tras «Dale»: identidad CSS compartida para toda la plataforma, ambos temas, acceso con campos subrayados y botones redondeados. 192 combinaciones de ruta/rol/tema/ancho aprobadas en Edge, contraste de tokens >=4,5:1, horario automático aprobado; check Django y prueba de acceso aprobados. Suite antigua de video interrumpida por expectativa de dos videos frente a la vista actual de uno; no se declara regresión funcional completa aprobada. [Evidencia y límites](../specs/009-estilo-petroleo-verde/validation.md). PostgreSQL iniciado para QA; servidor web solo en puerto 8000 para revisión, sin iniciar worker. Sin migraciones ni cambios de registros operativos. Siguiente acción: revisión visual del usuario; aceptación pendiente.

## Selección múltiple de zonas · 20-10-2026

T-003-13/RF-003-10 completada por solicitud directa: administrador selecciona zonas de página visible y confirma nombres/historial antes de eliminación atómica. Firma de selección, CSRF y auditoría; conserva otras zonas/cámaras/videos. 32 pruebas PostgreSQL y Edge lista/confirmación claro/oscuro y móvil aprobados. [Evidencia](../specs/003-zonas-avisos-reportes/validation.md). Sin migraciones ni zonas operativas eliminadas; runlocal actualizado. Aceptación del usuario pendiente.


## Límite de visitas · 20-10-2026

T-007-07 implementada: cantidad y selector Minutos/Horas; guardia autorizado explícitamente a cambiar solo límite desde Zonas. Conserva tiempos previos, permisos generales, snapshots y auditoría. 67 pruebas PostgreSQL y flujo Edge con guardia aprobados; [evidencia](../specs/007-monitoreo-estacionamientos/validation.md). Sin migración; runlocal actualizado. Aceptación del usuario pendiente.


## Corrección 20-10-2026 · Reproducción y panel accesible

T-007-06 completada por solicitud directa: play libre sin sesión, botón grande reproducir/pausar, iniciar monitoreo automático en una acción y opciones manuales cerradas. 21 pruebas PostgreSQL y suite Edge ampliada aprobadas. [Evidencia](../specs/007-monitoreo-estacionamientos/validation.md). Sin migraciones ni cambios de datos operativos; reinicio web/worker para cargar recursos. Aceptación del usuario pendiente.


## Actualización 20 de octubre de 2026 · 008

Vista cenital demostrativa autorizada con «Sí» e integrada en revisión de presencia y plazos; accesos directos desde Monitoreo/avisos y descarga SVG privada. Reutiliza historial de detección; modo manual sin historia verificable se marca desconocido. Esquema de plazas sin cubiertas, no cartografía ni reconstrucción de interiores. 40 pruebas PostgreSQL y seis comprobaciones visuales de componente aprobadas; [evidencia y límites](../specs/008-vista-cenital-alertas/validation.md). Sin migraciones ni datos operativos modificados; PostgreSQL iniciado para pruebas. Aceptación del usuario y recorrido completo operativo pendientes. Las entradas anteriores que siguen conservan su fecha histórica.


## Actualización 17 de octubre de 2026 · 007

Corrección posterior de revisión visual completada: contornos únicos verde/rojo; desconocido sin contorno; diagnóstico YOLO explícito; navegación de gestión solo lateral. Creación y seguimiento sin recargas documentales, redimensionamientos periódicos ni pérdida de foco en el ensayo Edge. 15 pruebas PostgreSQL y comprobación UI ampliada aprobadas; evidencia T-007-05 en validación 007.

Rediseño y monitoreo de plazas MP4 implementados por solicitud explícita: 41 polígonos guardados, clasificación de visitas configurable (ninguna inferida), ocupación estimada, sesiones persistidas y prueba manual acelerada, alertas internas. Migración 0012 aplicada tras respaldo y conservación de filas anteriores verificada restaurando una base temporal. Web y worker en http://127.0.0.1:8000/; login HTTP 200 y heartbeat vigente al comprobar. No garantiza continuidad tras reinicio.

146 pruebas de regresión completas aprobadas, luego 21 focalizadas finales aprobadas; Edge claro/oscuro y tres anchos con cero errores JS. [Evidencia y límites](../specs/007-monitoreo-estacionamientos/validation.md). [Uso](MONITOREO_ESTACIONAMIENTOS.md). Siguiente paso del usuario: designar cuáles plazas son de visitas y revisar contornos de perspectiva; usar Crear sesión y Continuar. Sin sesiones de prueba en base operativa. Aceptación/piloto pendientes. El estado del 14 de octubre que sigue es histórico.


Actualizado el **14 de octubre de 2026**. Entradas/visitas MP4 implementadas; zonas poligonales, eliminación confirmada e integración visual 005 conservadas. Describe archivos y alcance, no garantiza que servicios locales sigan ejecutándose entre sesiones.

| Campo | Estado |
|---|---|
| Proyecto | ParkVision IA, prototipo local sin sitio piloto |
| Base inspeccionada | Commit `089a4d6`; árbol limpio al retomar la adaptación, antes de los cambios documentales |
| Solicitud activa | Zona de entrada, clasificación persona/vehículo, visita marcada por guardia, límite y alerta usando tiempo del MP4; consulta sobre posible piloto |
| Fase autorizada | 006 aprobada con Si/Sigue; respaldo, migración y reinicio autorizados explícitamente |
| Implementación nueva autorizada | Entrada, seguimiento local, visita manual, reloj compartido MP4, aviso visual y PDF; no conectar cámaras ni retirar MP4 |
| Specs | 001 acceso/tema, 002 videos/análisis, 003 zonas/avisos/reportes, 004 entrenamiento/evaluación, 005 diseño/Perfil, 006 entradas/visitas MP4 |
| Cambios actuales | Cambios previos conservados; migración 0011, visitas/tracking, UI local y documentación; lap 0.5.13 añadido. Corrección mínima de clic de cancelación mientras otra solicitud sigue pendiente |
| Evidencia funcional disponible | 121 pruebas backend antes/135 después; ByteTrack con cajas controladas, visitas en Edge 155 y regresión UI anterior completa. Detalles y límites en validación 006 |
| Evidencia documental actual | [VALIDACION_SDD](VALIDACION_SDD.md) |
| Aceptación formal de las nuevas specs | Pendiente de revisión del usuario |
| Siguiente acción segura | Usuario configura zona Entrada y solicita reanálisis explícito para probar con sus MP4. Para piloto conocer marca/modelo y acceso autorizado, sin pedir contraseñas por chat |

## Qué funciona según código y evidencia previa

Incremento del 14 de octubre: [006](../specs/006-entradas-visitas-mp4/spec.md) implementado tras autorización. Casilla Entrada, ByteTrack, pasos persona/vehículo, registro manual con fotograma, duración en horas/minutos, reloj MP4 compartido, salida manual y aviso visual fuera de Monitoreo. No enlaza identidad entre cámaras ni reanálisis. Migración 0011 aplicada después de respaldo autorizado; comparación de registros anteriores de diez tablas sin cambios. Web HTTP 200, bloqueo de worker activo, heartbeat de 1 s y cero migraciones pendientes al comprobar. Pruebas/evidencia de cierre en [validación 006](../specs/006-entradas-visitas-mp4/validation.md). No se reanalizaron videos operativos ni se crearon visitas del usuario como prueba.

13 de octubre: polígonos de 3 a 20 puntos, arrastre/coordenadas, compatibilidad rectangular y snapshots por revisión. Backend 87 antes/115 ejecuciones después; UI completa con prueba táctil y PDF aprobados. Migración 0009 aplicada con respaldo autorizado; comparación de registros de ocho tablas antes/después sin cambios. `runlocal` iniciado en `http://127.0.0.1:8000/zonas/`, acceso HTTP 200, bloqueo de procesador activo y heartbeat de 2 s al comprobar; sin migraciones pendientes. No hay garantía de continuidad entre sesiones. Detalle y límites en [validación 003](../specs/003-zonas-avisos-reportes/validation.md).

Último ajuste T-005-05: menú renombrado a Perfil, incluidos encabezado y etiquetas accesibles. Tres pruebas de cuenta antes/después y suite UI completa aprobadas; sin otros cambios funcionales. Vista previa propia actualizada en puerto 8001; evidencia en [validación 005](../specs/005-diseno-espacio-personal/validation.md).

Acceso/roles/administración, auditoría, MP4 privados, reproducción y reanálisis con worker separado, zonas rectangulares, avisos con revisión humana, overlay con contador/audio, PDF por análisis y tema automático. CLI local para comprobar datasets y preparar entrenamiento/validación. Detalle y límites en [índice de specs](../specs/README.md).

## Qué no debe darse por terminado

- Precisión medida o entrenamiento completo de un modelo propio; la ejecución de YOLO no demuestra exactitud.
- Autorizaciones verificables de residentes/reservas, cámaras en vivo, pérdida de imágenes de cámara y ocupación certificada. Las visitas manuales MP4 sí están implementadas.
- Monitor con navegador cerrado, retención/reportes agregados y recuperación integral probada.
- Usabilidad validada con mayores, benchmark multicámara y despliegue Docker de visión.
- Caso de prueba dedicado para vehículo exactamente en 30 s: no identificado durante el mapeo; no se afirma bug, se registra cobertura parcial en spec 003.

## Punto de reanudación

1. Leer [AGENTS](../AGENTS.md), este estado, [método](METODO_SDD.md) y solo la spec afectada.
2. Comprobar Git y cambios del usuario; no asumir árbol limpio por el estado de esta entrega.
3. T-002-06 completada: fallo previo reproducido y suite actual aprobada. Si se elige evaluar YOLO, acordar fuentes, clases, escenarios, recursos y criterio de T-004-02; los experimentos y la activación de pesos no están autorizados.
4. No reiniciar servicios, entrenar, cambiar pesos ni migrar datos por leer esta nota. Solicitar autorización del alcance concreto cuando corresponda.

## Archivos de la entrega documental

Nuevos: `specs/README.md`, cuatro carpetas con spec/plan/tasks/validation, cuatro plantillas; `docs/METODO_SDD.md`, `DECISIONES.md`, `ESTADO_PROYECTO.md`, `ROADMAP.md`, `VALIDACION_SDD.md`.

Actualizados: `AGENTS.md`, `README.md`, `docs/ALCANCE.md`, `ARQUITECTURA.md`, `TRAZABILIDAD.md`, `VALIDACION.md`, `PROYECTO_Y_DECISIONES_TECNICAS.md`. Se corrigen descripciones obsoletas de alertas/revisión/PDF conservando el historial. No se hizo commit, push ni despliegue.

## Cambio posterior T-002-06

Código: `scripts/check_video_ui.py`. Seguimiento: este estado, `docs/VALIDACION.md`, `TRAZABILIDAD.md`, `ROADMAP.md`, `METODO_SDD.md`, `VALIDACION_SDD.md`, `specs/README.md`, plan/tareas/validación de 002 y validación de 003. Se conservan los cambios pendientes de la adopción; no se sobrescribieron cambios ajenos.

PostgreSQL existente fue iniciado con autorización para las pruebas del 10 y se dejó iniciado; las pruebas del 11 comprobaron nuevamente su disponibilidad. No se reinicializó ni se cambió su configuración. Las bases y servidores de QA son temporales. Resultados y limitaciones en [VALIDACION](VALIDACION.md).

## Propuesta visual 005

El 11 de octubre se preparó una maqueta aislada de login/panel con «Mi espacio» retráctil, usando el logo existente y ejemplos identificados. En esa fase no se modificó la aplicación. Ocho combinaciones de tamaño/tema pasaron las comprobaciones de maqueta en Edge. Posteriormente el usuario aprobó la integración con «Si»; T-005-03 modifica la interfaz real conservando autenticación, datos y horario. Evidencia separada en [validación 005](../specs/005-diseno-espacio-personal/validation.md).

Al cerrar T-005-03 se inició una web de desarrollo local en `http://127.0.0.1:8000/acceso/`, con respuesta HTTP 200, solo web y sin iniciar YOLO. No se cambió `.env` ni se aplicó el nombre de base QA a ese proceso. Su continuidad no está garantizada tras cerrar sesión/reiniciar el equipo. Para operación conjunta, conservar el comando `runlocal` documentado en README y evitar el puerto ocupado.

T-005-04: tema de vuelta junto al recinto; resto del menú igual. Tres pruebas backend focalizadas antes/después y suite UI completa final aprobadas; un primer intento UI falló esperando cancelación de análisis, repetición sin cambiar ese flujo aprobada. No se repitieron las 87 pruebas completas ni la suite horaria independiente. Vista actualizada `http://127.0.0.1:8001/acceso/`, HTTP 200; el servidor anterior no se detuvo. Sin cambios de datos, CSS, JavaScript ni procesador.

## Propuesta del 20 de octubre de 2026 · 008

Solicitud: imagen demostrativa cenital por alerta de zona, espacios vacíos y áreas sin techo. Spec, plan, tareas y validación preparados en [008](../specs/008-vista-cenital-alertas/spec.md). Implementación pendiente de autorización posterior a presentar el alcance, según método SDD. Sin cambios funcionales ni datos operativos modificados.

## Actualización frontend · 15-11-2026
Primera capa visual de 013 aplicada: azul/gris día/noche, navegación y controles. Django check y 192 comprobaciones Edge/PostgreSQL aprobadas. Cambios funcionales de 013 pendientes. Cambios previos conservados.

Actualización de navegación 15-11-2026: T-013-10 implementada y verificada. Visitas cambia fuente en un clic, acceso desde Monitoreo y enlaces de configuración concentrados en administrador. Registro vivo/contacto sigue pendiente. Evidencia en validación 013.

Actualización 15-11-2026, avisos: tarjeta muestra un aviso por vez con Confirmar/Descartar y contador. Historial conserva correcciones en AuditEvent con control de concurrencia. Revisión de falla no certifica reparación ni cierra estancia. 12 pruebas PostgreSQL y QA Edge aprobadas. Sin migración ni borrado operativo. Cámara real, SMS, multicámara y registro vivo siguen pendientes.

## Prioridad del usuario · retiro MP4 · 15-11-2026
Borrado operativo solicitado y completado tras respaldo privado restaurado/comparado: 5 archivos, 5 fuentes, 16 análisis, 8.235 detecciones y sesiones asociadas retirados. Auditoría conservada. Cero registros de dominio MP4 verificados. Monitoreo abre directamente cámara de celular cuando no hay fuentes. 36 pruebas aisladas aprobadas y acceso HTTP 200. Celular real pendiente de IP/ruta MJPEG. Evidencia en validación 013.

Actualización cámara 15-11-2026: corregidos crash por archivo bloqueado en Windows y relevo de imágenes. Tutorial y denominaciones de celular retirados. 38 pruebas y QA Edge de 23 capturas aprobadas; continuidad sintética sin blancos. Web y worker recargados. Teléfono rechaza conexión HTTP en endpoint guardado; pendiente reiniciar servidor Android o dirección vigente. Evidencia en validación 013.

Fluidez de cámara 15-11-2026: vista previa consulta cada 100 ms con límites de solicitudes y pausa en pestaña oculta. QA sintético: 55 imágenes/6 s, cero blancos y 23 capturas aprobadas. Actualización web aplicada. Inferencia conserva cadencia previa y FPS reales del teléfono pendientes de medir.

Fluidez con análisis activo, 15-11-2026: captura/publicación visual desacopladas de inferencia. La publicación de video no genera ocupación ni alertas. 41 pruebas y QA de integración aprobados, 56 imágenes/6 s y cero blancos con resultados simulados lentos. Procesos actualizados y web 200. Cámara mantiene su modo detenido previo a la recarga, lista para activar análisis. Medición física pendiente.

## Ajuste posterior de Inicio · 16-11-2026

RF-013-12/T-013-18 implementado y verificado: tarjeta Visitas en curso, sin atajos Monitoreo/Visitas/Informes en encabezado; menú lateral conservado. 48 pruebas y 16 capturas aprobadas. Web recargada. Aceptación visual del usuario pendiente.

18-11-2026, cierre T-013-22: web local disponible en http://127.0.0.1:8000/acceso/ (HTTP 200), sin iniciar cámara ni análisis. Aceptación visual pendiente.

25-11-2026. Monitoreo muestra tres cámaras simultáneas en una pestaña. Migración 0019 aplicada y validada con recuperación comparada. Se verificaron tres emisores MJPEG sintéticos, controles independientes y ajuste a 1440 y 390 píxeles en Edge. Queda probar los celulares en la red del recinto.

25-11-2026. RF-013-21 sustituye la presentación fija de tres tarjetas. El mosaico permite añadir una a cuatro cámaras. La migración 0020 amplía la restricción del cuarto canal y conserva las cámaras guardadas.

## 08-12-2026 · Detección en cuatro cámaras en vivo

RF-013-22/T-013-28 implementado. Siete pruebas focalizadas aprobadas con cuatro señales de prueba y YOLO real. Ver [validación y fallos previos de la suite general](../specs/013-operacion-vivo/validation.md). Pendiente ensayo con los dispositivos de la presentación.

09-12-2026. Corregido el fallo de visualización del mosaico con lectores JPEG anteriores al activar análisis. La web local sirve el cliente actualizado. Prueba en Edge con cuatro señales aprobada. Pendiente comprobar las dos cámaras físicas cuando respondan desde el PC.

10-12-2026. El procesador en vivo admite el servicio ONNX opcional (RF-013-23/T-013-29). Se validaron el paquete nativo, la equivalencia CPU y el mosaico con servicios separados en el mismo equipo. Pendiente ensayo en servidor externo con cámaras físicas. Ver [validación](../specs/013-operacion-vivo/validation.md) y [guía del servidor](../inference_service/README.md).

RF-013-24 / T-013-30 · 15-12-2026. Mosaico con HTTP privado por cámara en tramos de 12 s, pausa en segundo plano y respaldo individual. Se conservan las rutas JPEG y JSON y el supervisor de inferencia. Validado en local. Pendiente publicación y ensayo en la nube.

RF-013-27 y RF-013-28 implementados en local con reutilización de fotogramas y casilla Vertical. Falta medir transferencia y fluidez con celulares físicos. AWS quedó apagado. [Validación](../specs/013-operacion-vivo/validation.md).

RF-013-29 / T-013-35 implementado localmente. El mosaico actualiza video y detecciones a ritmos independientes. Verificado con dos y tres canales simulados en Edge y PostgreSQL. Pendiente medir con teléfonos físicos. [Validación](../specs/013-operacion-vivo/validation.md).

RF-013-30 / T-013-36 implementado y verificado en local. Inicio muestra todas las cámaras configuradas y descarta métricas vencidas. Falta comprobar el recorrido con los dos teléfonos y la maqueta. Reportes se retoma después de validar Inicio.

RF-013-31 / T-013-37 activado localmente. El mapa reproduce la maqueta impresa con los códigos A01–A07 y B01–B05. La observación física queda pendiente de calibrar las plazas y probar la señal.
