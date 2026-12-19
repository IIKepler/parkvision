# Mapa espacial de plazas

## Uso vigente · 18-11-2026

Administración entra en **Plazas** y pulsa **Nueva plaza**. Escribe el nombre, elige Normal, Visita o Accesible y guarda. Puede seleccionar una plaza en el plano o en el selector, arrastrarla para moverla y ajustar su forma mediante los vértices. **Guardar plaza** conserva los cambios; **Cancelar** descarta la edición. El plano también se consulta desde Inicio. Guardia solo consulta desde Inicio.

Al seleccionar una plaza aparecen cuatro puntos blancos. Arrastra cada punto para ajustar esa esquina de forma independiente, incluso con la plaza girada; las otras esquinas conservan su posición. Arrastrar el interior mueve el conjunto. También se puede enfocar un punto con el teclado y usar las flechas, con Mayús para un paso mayor. Guarda para conservar la forma al recargar; Cancelar recupera la forma guardada. El editor limita el arrastre para evitar cruces y figuras degeneradas.

El panel numérico de posición, tamaño y orientación está oculto por solicitud posterior del usuario. La edición se realiza sobre el plano; nombre y tipo siguen disponibles. Los valores geométricos se conservan internamente para guardar la forma. La forma personalizada se guarda mediante cuatro vértices locales en el campo aditivo vertices de 0018_map_corner_vertices; los registros anteriores conservan su rectángulo y orientación. El ajuste del mapa no cambia contornos de inferencia ni evidencias. Conservar el esquema al revertir código evita perder estos vértices.

Plazas no muestra cámara ni botones de conexión/análisis, ni necesita imagen reciente para crear o editar. La dirección, conexión y análisis del celular se gestionan en **Monitoreo**. Guardar el plano no inicia la cámara, no cambia sus contornos y no reinicia sesiones ni estancias.

Las zonas de cámara existentes aparecen automáticamente y se pueden personalizar en el plano. Las plazas nuevas son independientes de la cámara y se muestran **Sin observación**: no se vinculan automáticamente a una detección por ocupar una posición similar en el dibujo. El tipo es una clasificación visual; no crea alertas nuevas ni acredita autorización de accesibilidad. Verde/rojo solo corresponden a observación vigente de una zona asociada. Ante caducidad o desconexión, la ocupación pasa a desconocida y se conserva el dibujo.

El mapa es esquemático, sin escala física. Los porcentajes expresan posición y tamaño dentro del plano. No se reconstruyen medidas, líneas de estacionamiento ni zonas ocultas a partir de una imagen. No se crean plazas ficticias al abrir la página; un plano sin registros se indica explícitamente.

La ampliación 0017_independent_map_spaces hace opcional el vínculo de LiveMapPlacement con LiveParkingZone y agrega nombre/tipo visual. Preserva posiciones, geometrías y datos anteriores; no añade plazas operativas de ejemplo. Las escrituras requieren administración activa, POST/CSRF y revisión vigente para evitar sobrescrituras concurrentes. Posición, tamaño y rotación se validan en servidor, incluidos sus límites dentro del plano. El GET no crea datos.

La reversión preferente conserva el esquema y los datos. No revertir 0017 eliminando campos o restableciendo zona obligatoria con plazas independientes sin exportación privada y autorización. El verificador de recuperación compara los valores de todas las columnas anteriores, incluidas las tablas modificadas, y valida la nueva migración en una base separada antes de aplicarla a la operativa.

Verificación actual: 40 pruebas PostgreSQL aprobadas y recorrido Edge con persistencia en base aislada, 12 capturas a 1440/390/320 px en ambos temas y roles. Incluye creación, edición, arrastre, giro en borde, cancelación, recarga y caducidad sin red. Migración 0017 aplicada después de restaurar/comparar el respaldo privado runtime/backups/increment013_map_edit_20261118_191908/report.json; preservadas 36 tablas/591 filas anteriores. Sin conexión de cámara ni prueba de exactitud de YOLO. Aceptación visual pendiente.

## Referencia histórica · implementación del 16-11-2026

Los apartados siguientes describen el incremento original y sus pruebas históricas. La ubicación de controles y la edición vigente se rigen por el apartado anterior.

## Uso

En Monitoreo aparecen cámara y mapa del estacionamiento. Verde: libre estimado con observación vigente; rojo: ocupado; gris: sin observación. Un símbolo de vehículo solo indica una plaza ocupada, no posición, marca ni identidad del vehículo. La etiqueta amarilla identifica visitas; la azul, accesibles. El tipo no sustituye el estado de ocupación.

Administración abre Configurar cámara y plazas, conecta la cámara para obtener una imagen válida y dibuja los contornos de las plazas sobre la imagen. Ese editor conserva los controles y reglas existentes: puntos, deshacer, validación y bloqueo de cambios con análisis activo. No se necesitan MP4. Las zonas vigentes aparecen automáticamente en el plano, ordenadas inicialmente en filas. No se crean plazas adicionales por estimación de una imagen.

Para ajustar el plano: Ajustar distribución → seleccionar una plaza, o pulsarla en el plano → posición horizontal/vertical, ancho/largo, orientación → Guardar distribución. Cancelar descarta el ajuste sin modificar datos. Clasificar como accesible es una declaración visual administrativa; no reconoce autorizaciones. Una plaza de visita conserva su tipo y no admite simultáneamente esa marca accesible en esta primera versión. La regla de visita se modifica en la configuración de plaza existente.

Ampliar plano aumenta la vista disponible; en móvil permite desplazamiento horizontal dentro del plano. Vista completa vuelve a la distribución compacta. El guardia puede consultar/ampliar pero no editar. No se requieren datos personales para usar el plano.

Cámaras y Zonas se retiraron del menú lateral; sus funciones de cámara/plazas vivas están en Monitoreo. Los enlaces históricos siguen disponibles. Sin fuentes MP4, /zonas/ y /zonas/nueva/ llevan a la configuración viva; editar una zona histórica conserva su ruta. No se borran contornos ni evidencias.

## Plano de la maqueta de 12 plazas

La opción local `PARKVISION_MAQUETA_MAP=true` muestra en Inicio y Plazas el plano impreso. A01–A07 están a la izquierda y B01–B05 a la derecha. A01 es de visita y A07 y B01 son accesibles. En Plazas, **Abrir editor de plazas** conserva el acceso a la distribución editable anterior.

El plano muestra la ocupación de una plaza cuando existe una única zona de cámara con el mismo código y una observación vigente. Por ejemplo, el código A03 en el plano usa el estado de la zona calibrada A03. Las plazas pendientes de calibración, con códigos ambiguos o sin señal quedan **Sin observación**. Activar la vista conserva los contornos, nombres y registros ya guardados. Desactivar la opción y reiniciar el servidor recupera la vista general en Inicio.

## Alcance y límites

Es un esquema local determinista, inspirado en la referencia del usuario, no un levantamiento físico ni una imagen satelital. Las posiciones sugeridas y el pasillo son ilustrativos; administración debe ajustarlos. La perspectiva de una sola imagen no reconstruye medidas reales. No se estiman distancias, áreas de cobertura de cámaras ni vehículos bajo zonas ocultas. No hay calibración automática ni detección nueva de líneas de plazas.

Cada elemento corresponde a una zona viva. La ocupación proviene del mismo estado vigente utilizado por la cámara. Si el análisis o la imagen ya no son frescos, las plazas pasan a gris; el navegador también hace caducar la observación sin conexión. Un ajuste del plano no cambia los contornos usados por YOLO, ni revisión de zona, sesión, estancia o plazo. No se aplica esta distribución nueva retrospectivamente a las evidencias de alertas históricas.

La instalación sigue admitiendo una cámara viva según su modelo actual. Esto no implementa las cuatro cámaras pendientes ni deduplicación de plazas físicas entre cámaras. Los contadores representan zonas configuradas, no capacidad certificada.

## Datos y recuperación

Migración aditiva 0016_live_map_placement: tabla LiveMapPlacement por zona, con posición/tamaño normalizados, orientación, clasificación accesible y revisión. POST solo para administración con CSRF; bloqueo de instalación y versión impiden sobrescribir ajustes concurrentes. Coordenadas/rotaciones deben quedar dentro del plano. GET no crea ni modifica posiciones. Sin paquetes nuevos, cloud, entrenamiento ni cambio de pesos.

Aplicada después de respaldo privado, restauración separada, comparación, migración en recuperación y comprobación de que las filas anteriores no cambiaron. Informe privado: runtime/backups/increment013_map_20261116_182352/report.json. Conservadas 35 tablas/551 filas previas. Cámara permaneció detenida; no había estancias activas al recargar.

Reversión preferente: restaurar código anterior dejando la tabla nueva y sus datos. No ejecutar reversión de 0016 sobre distribuciones guardadas sin exportarlas y autorizar la pérdida. Para recuperar datos, restaurar el dump en otra base, comparar y decidir cómo conservar registros posteriores antes de seleccionar esa copia. No restaurar automáticamente sobre la base operativa.

## Archivos modificados en T-013-19

- operations/models.py; migrations/0016_live_map_placement.py: persistencia aditiva.
- operations/live_map.py; config/urls.py: distribución, estado, permisos y guardado.
- templates/operations/live_map.html; live_monitor.html; templates/base.html: plano y navegación.
- static/js/live_map.js; live_monitor.js; static/css/live_map.css: vista, ampliación, edición, caducidad y etiquetas de cámara compactas.
- operations/zone_views.py: transición de enlaces sin fuentes MP4 al editor vivo.
- operations/tests/test_live_map.py; scripts/check_live_map_ui.py: pruebas de estado, geometría, permisos y presentación.
- scripts/verify_monitor_migration.py: etiqueta opcional 013_map, anteriores conservadas.
- README, ESTADO_PROYECTO, DECISIONES, TRAZABILIDAD, VALIDACION, spec 008 y documentos de spec 013: alcance, trazabilidad, evidencia y recuperación.

No se sustituyeron los cambios anteriores de Inicio/Visitas ni se publicaron commits.

## Verificación

Dos combinaciones PostgreSQL aprobadas: 55 pruebas (mapa, visitas operativas, monitoreo, avisos) y 65 (mapa, zonas, polígonos, duración y eliminación histórica). Las siete pruebas de mapa se repiten en ambas combinaciones. Incluyen cambios con estancia activa que preservan inicio y límite; fuente sin observación; geometría intacta; roles/CSRF; versiones concurrentes; límites y valores no finitos.

Edge aislado con 20 plazas, fotograma y estados sintéticos: 16 capturas a 1440/768/390/320 en ambos temas y roles, sin errores JS/desbordamiento. Guardado real en base de pruebas, tipo accesible, ampliación móvil y gris al desconectar. El primer intento de desconexión mantenía una respuesta simulada que seguía devolviendo observaciones incluso offline; se retiró esa ruta antes de desconectar y las dos repeticiones posteriores pasaron. No fue una medida de precisión de YOLO. Evidencia privada runtime/ui/live-map/report.json.

No se ejecutó toda la suite global ni una prueba de calibración/cámara real: no hay una nueva calibración ni una nueva inferencia en este incremento. La aceptación visual del usuario sigue pendiente.

## Verificación de vértices · 18-11-2026

RF-013-17/T-013-23: 42 pruebas PostgreSQL y Edge con 12 capturas aprobados. Los cuatro puntos se comprueban individualmente, con teclado, giro, persistencia tras recarga y conservación de las otras tres esquinas. Migración 0018 aplicada después de respaldo restaurado/comparado (36 tablas/595 filas anteriores preservadas), informe privado runtime/backups/increment013_map_vertices_20261118_194135/report.json. Web local y JS actualizados HTTP 200. No se inició cámara ni se midió precisión de YOLO. Aceptación visual pendiente.
