# Registro de decisiones de ParkVision IA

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

