# Plan 013

1. Congelar inventario del árbol con cambios previos y dependencias de rutas, modelos, archivos privados y pruebas. La inspección inicial localizó LiveCamera, LiveStay y LiveExpiry, mientras turnos y transporte SMS requieren desarrollo.
2. Resolver destinatarios y número de fuentes para fijar cambios de datos. Preparar migraciones aditivas de visitas vivas, contacto, turnos y entrega SMS. Mantener evidencia y duración de estancias vivas anteriores.
3. Implementar primero recorrido operativo con plantillas Django y CSS/JS actuales. Registro contextual y revisión de alerta con motivo. Exportación privada de operación viva.
4. Implementar turnos y outbox SMS con adaptador de proveedor y modo de prueba. Activación real requiere configuración y autorización de envío.
5. Respaldar datos y medios privados, comprobar recuperación en base separada y presentar inventario exacto de borrado. Ejecutar únicamente la eliminación MP4 autorizada tras aprobar el incremento.
6. Retirar rutas, plantillas, scripts y dependencias exclusivamente MP4 cuando el nuevo recorrido y su actualización estén probados. Conservar cadena de migraciones. Ajustar pruebas según las sustituciones documentadas.
7. Verificar PostgreSQL, navegador, permisos, fallos y recuperación. Registrar resultados actuales, límites físicos y uso.

Reversión de código mediante diff propio conservando cambios previos. La recuperación de datos borrados exige restaurar el respaldo en una base separada y acordar la recuperación operativa. Bajar migraciones eliminando nuevas tablas perdería registros nuevos. No usar esa vía automáticamente.

## Detección general sin zonas
T-013-15: permitir inicio sin plazas en live_views, conservar sesión vacía; producir recuentos de clases desde publish del worker, leerlos con permiso/frescura en live_state y mostrarlos en live_monitor. Conservar la separación video/análisis y la evaluación de plazas configuradas. Verificar PostgreSQL y navegador con cero zonas, persona, vehículo, resultado vacío, caducidad, cambio de generación y permisos. Comprobar que no se generan avisos por detectar objetos en esta vista general.

T-013-16: rediseñar dashboard_metrics.html y monitor_metrics.js con CSS local dedicado. Reutilizar monitor_metrics.summary y permisos actuales. Tarjetas, distribución de estados, resumen de cámaras y métricas de administración. Mantener rutas. Comprobar ambos roles/temas/móvil y datos sin observación, desconexión y navegación por teclado.

## T-013-17 · alcance aprobado de visitas

Agregar OperationalVisit y OperationalVisitExpiry sin alterar tablas existentes. Servicio valida campos/duración y decide visibilidad por reloj de servidor; vistas autenticadas de registro/estado/salida, plantilla compacta sin datos personales iniciales y JavaScript con ocultación local al plazo. Mantener visit_list como ruta principal y sesiones MP4 históricas en sus URLs existentes. Integrar vencimiento anónimo con avisos/revisiones y métricas; observación en worker vivo aun con cámara detenida, además del POST de novedades como recuperación. La disponibilidad del aviso depende del worker o consulta, sin prometer entrega puntual.

Riesgos: datos ya vistos no pueden revocarse fuera del sistema; pérdida de worker demora aviso, no cambia vencimiento ni permisos. Respaldo privado, restauración PostgreSQL separada, comparación de filas y migración allí antes de aplicar esquema operativo. Reversión preferente desplegar código previo conservando tablas; no revertir esquema con datos nuevos sin exportación privada y autorización.

T-013-18: modificar plantilla de Inicio, JS de métricas y distribución CSS para cinco indicadores; conservar API, roles y menú lateral. Sin migraciones. Ajustar QA y probar conteo antes/después de salida, ambos roles y tamaños/temas.

T-013-19 aprobada: LiveMapPlacement aditiva y API independiente del polling de video; servicio de distribución y validación de límites/rotación; SVG local con pasillo y plazas, edición administrativa con vista previa. live_monitor integra cámara y plano y configuración de contornos; base retira accesos duplicados. Esquema no permite inferir distancia/ocupación por posición. Backup/restauración comparada antes de 0016; rollback de código conservando tabla. Pruebas PostgreSQL y Edge aislado antes de despliegue. Sin librerías nuevas, pesos ni procesamiento dentro de petición.

T-013-20: separar plantilla de cámaras de editor administrativo Plazas; mapa automático sin formulario ni uso de posiciones manuales en Inicio. Mantener rutas anteriores y deshabilitar guardado de distribución sustituido. Recuadros efímeros privados por secuencia de fotograma con TTL; web no hace inferencia. Mostrar detecciones sobre imagen analizada correspondiente para evitar dibujar cajas antiguas sobre video de otro instante; mantener vista fluida sin cajas desincronizadas y detalle analizado separado si hace falta. Servicio de eliminación con bloqueo y confirmación; comando de reinicio protegido por backup restaurado y fingerprint exacto, sin permisos adivinados. Sin migración nueva. Pruebas PostgreSQL y navegador; conservar visitas/usuarios y contratos salvo sustituciones documentadas.

T-013-21 (RF-013-15), solicitud directa 18-11-2026: ajustar notifications.html y notifications.js. Título fijo Alertas; omitir fuente/motivo/detalle solo al presentar visitas operativas (ID operational-). Conservar información del feed e historial. Verificación proporcional: controles existentes, navegador con datos sintéticos y estáticos preparados; sin migraciones ni cambios de datos operativos.

Ampliación T-013-21: retirar únicamente el enlace lateral en base.html y verificar que el botón superior sigue vinculado a la ventana de alertas.

T-013-22 (RF-013-16), solicitud directa 18-11-2026: live_plazas.html reutiliza live_map.html/JS/CSS, elimina dependencia de live_monitor.js y los controles/formularios de cámara. Vista plazas conserva administración y GET, sin preparar imagen ni sesión. Conexión/configuración cámara en Monitoreo; API de mapa existente sin nuevas escrituras. Verificar mapa detenido, vigente, caducado y vacío, conservación de datos y permisos, más navegador responsivo. Sin migración ni modificación de geometría/datos operativos. Creación/edición sobre mapa pendiente de aclaración opcional.

Ampliación T-013-22 autorizada por respuesta «Crear y editar plazas en el mapa»: hacer zone opcional en LiveMapPlacement, agregar nombre/tipo visual sin cambiar datos existentes. Estado une plazas independientes y zonas de cámara con distribución personalizada cuando exista. Restaurar POST de mapa con autorización, CSRF, bloqueo y revisión; no transformar posiciones del plano en contornos de cámara. Editor embebido solo en Plazas: nueva plaza, selección, desplazamiento y campos de nombre/tipo/tamaño/orientación; Inicio consulta. Pruebas PostgreSQL de independencia, concurrencia, validación y conservación de evidencias; Edge con persistencia aislada. Generar migración, respaldar/restaurar/comparar esquema operativo con verificador antes de aplicar. Sin activar cámara ni cargar YOLO. No se incluye borrado de plazas ni vínculo automático de una plaza nueva con detección.

T-013-23 (RF-013-17), autorizada por solicitud directa: añadir vertices JSON a LiveMapPlacement, con [] como rectángulo compatible y cuatro puntos locales entre 0 y 1 para forma personalizada. Validar cuadrilátero convexo en API; enviar/recuperar forma preservando peticiones antiguas que omiten vertices. Dibujar polígono y cuatro tiradores solo en selección editable; convertir arrastre a coordenadas del plano considerando giro, reajustar marco y normalizar puntos conservando los otros vértices. Mantener edición numérica/movimiento del conjunto; teclado en tiradores. Retirar % de etiquetas. Verificar persistencia, límites, rechazo de cruces/degeneración, cancelación y roles en PostgreSQL/Edge. Aplicar migración solo después de respaldo restaurado y comparación de columnas anteriores.

T-013-24/RF-013-18 autorizada por solicitud directa: reemplazar el bloque visible de geometría de live_map.html por cinco inputs hidden conservando nombres usados por live_map.js. Adaptar la preparación de geometría sintética del QA existente a campos internos; verificar el recorrido actual y revisar capturas. Sin JavaScript operativo, esquema ni reglas nuevas. Recargar web local para actualizar plantilla cacheada.

T-013-25/RF-013-19 autorizada por solicitud directa: modificar live_worker.run para despacho sin espera artificial de 0,5 s (techo 20/s, loop 25 ms, control de salud 250 ms), manteniendo captura drenada y pendiente única. Reducir polling del navegador a 50 ms; imagen analizada automática cuando válida, transporte durante preparación/caducidad, cajas del snapshot mostrado. Eliminar conmutador y evitar reiniciar tamaño de canvas en cada consulta. Limitar decodificación pendiente y descartar generaciones/secuencias antiguas. No migraciones ni cambio de pesos/tamaño de inferencia. Prueba de scheduler con captura/inferencia controladas y PostgreSQL; UI aislada de fluidez con cajas por fotograma y fallos/caducidad. Recargar web y worker preservando estado/sesión con --resume, verificar ambos bloqueos/HTTP y registrar límites de medición.

Ampliación técnica de T-013-25 dentro de la fluidez solicitada: consulta de estado con opción with_frame=1 entrega imagen acotada y metadatos del mismo snapshot en una respuesta privada; after permite omitir JPEG ya mostrado. Se conservan los endpoints anteriores, permisos y límite de JPEG de 2 MiB. Evita una segunda autenticación/conexión por cada imagen. No se cambia CSP ni se crea historial de imágenes. Validar bundles vacíos/repetidos/caducados, preview de preparación y correspondencia exacta con análisis.

## Integración del visor de tres cámaras

Ampliar RF-013-02 según RF-013-20. Mantener la cámara principal y sus sesiones. Añadir dos canales de visualización con configuración persistente, captura MJPEG en el procesador existente y entrega autenticada de la última imagen. Validar PostgreSQL, caducidad, aislamiento de canales y disposición de las tres tarjetas en Edge.

## Alta progresiva en Monitoreo

Extender la restricción de MonitorCamera al canal 4. Renderizar las cámaras existentes, calcular el siguiente número libre y comprobarlo bajo bloqueo de instalación al guardar el alta. Verificar permisos, recarga, conservación de conexiones y tamaños de pantalla en PostgreSQL y Edge.

## Análisis del mosaico en vivo

Compartir el proceso YOLO y su bloqueo PostgreSQL entre las cámaras. Alternar por turno el último fotograma disponible de cada canal. Asociar la respuesta al canal, revisión y captura originales. Mantener una vista previa cuando falte análisis vigente y verificar aislamiento con PostgreSQL y señales sintéticas.

## Inferencia independiente en vivo

RF-013-23. Mantener la captura y el reparto de turnos en el supervisor. Permitir que el procesador de inferencia envíe el JPEG a una API autenticada que ejecute el modelo ONNX. Verificar equivalencia, asociación al fotograma y recuperación del mosaico tras una caída de la API.

RF-013-24. Ofrecer respuestas privadas de duración limitada sobre HTTP, con reconexión y respaldo por consultas individuales. Conservar los endpoints existentes y el supervisor.

RF-013-25. Reutilizar las métricas de Inicio y los metadatos de los resultados recientes. Validar revisión y caducidad sin enviar imágenes ni abrir transmisiones. Mantener la ocupación de plazas separada.

RF-013-26. Ejecutar ONNX Runtime Web en un trabajador del navegador con recursos propios. Entregar solo imágenes vigentes con identificadores de un solo uso y validar las respuestas. Compartir resultados mediante la ruta actual de publicación. Probar relevo de pestaña y ausencia de observación.

RF-013-27. Compartir en memoria de la pestaña el JPEG del motor con los dos lectores del mosaico. Usar huella del contenido y concesión de la sesión. Comprobar compatibilidad con entrega completa y sin modificar la programación de captura.

RF-013-28. Guardar una casilla Vertical por fuente y aplicarla en el proceso de captura antes de publicar. Bloquear cambios con zonas activas para evitar alterar su calibración.

RF-013-29. Seleccionar la captura más reciente en los lectores del mosaico. Enviar los resultados como metadatos independientes y conservar el contrato anterior para otros lectores.

RF-013-30. Añadir estado y vigencia desde el resumen existente, sin abrir video desde la consulta de métricas. Caducar ocupación y vehículos por separado en el navegador.

RF-013-31. Activar la vista de maqueta mediante configuración local. Servir las doce plazas con geometría del plano impreso y reutilizar los estados vigentes de las zonas con el mismo código. Conservar la distribución editable.
