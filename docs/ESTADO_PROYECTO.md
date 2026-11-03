# Estado y punto de continuación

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
