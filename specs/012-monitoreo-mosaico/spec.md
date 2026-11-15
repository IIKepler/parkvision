# 012 · Monitoreo en mosaico y acceso a cámara del celular

Fecha: 09-11-2026. Estado: alcance aprobado con «Si» e implementado. Verificación automática/local documentada en [validation](validation.md). Ensayo Android, rendimiento de campo y aceptación del usuario pendientes. Los apartados «propuesto» conservan la definición aprobada y su origen, no una nueva solicitud de aprobación.

Origen: el usuario pide cuadros menores, al menos cuatro cámaras en pantalla, un apartado para cámara de celular en vivo y retirar selector de cámara, Visitas e Iniciar monitoreo de la pantalla principal. Aclaración recibida: «Conservar visitas aparte y activar al reproducir».

Ampliación solicitada el 09-11-2026, antes de aprobar: presentación tipo dashboard, métricas de libres/ocupados y monitoreos, cuadros rojos/verdes y panel de administrador con indicadores distintos de los del guardia. Las imágenes son referencia de composición y jerarquía; sus cifras, etiquetas «En vivo» y «Sistema operativo» no son datos del proyecto. Se mantiene el mosaico propio, sin copiar los reproductores/escenas ficticias de la referencia.

## Alcance propuesto

Un único incremento para aprobar, con dos líneas de trabajo: mosaico MP4 y reorganización de visitas (012), y cámara Android MJPEG local con el alcance técnico ya propuesto en [011](../011-camara-en-vivo/spec.md). Reutilizar 011, no crear un segundo diseño de cámara ni duplicar sus requisitos. La integración de vivo incluye señal, plazas, ocupación estimada, permanencia y avisos internos definidos allí; no incluye registro de entradas/visitas ni PDF de sesiones en vivo.

Monitoreo abre el mosaico de grabaciones y ofrece «Cámara en vivo» como apartado separado. Hasta cuatro MP4 visibles por página; una cámara Android en vivo en esta primera versión. No se promete inferencia simultánea de cuatro cámaras reales. No retirar datos, rutas, simulación manual, análisis previo o herramientas diagnósticas por simplificar la presentación.

Se añade una franja compacta de métricas operativas encima del mosaico y un resumen de espacios en el detalle de cada ficha. El Inicio existente (`/`) ofrece panel operativo al guardia y panel de administración al administrador, sin crear una segunda plataforma ni nuevos roles. Gráficos y actividad ampliada del administrador se ubican en Inicio para conservar cuatro imágenes visibles en Monitoreo.

## Requisitos y aceptación

| ID | Comportamiento observable | Casos límite y aceptación prevista |
|---|---|---|
| RF-012-01 | Cuadrícula inicial de dos columnas por dos filas en escritorio, con cuatro fuentes habilitadas distintas cuando existan. Sin selector global «Cámara para revisar» ni botón «Mostrar cámara». | A 1366×768 y 1440×900, zoom 100 %, las cuatro imágenes y sus controles esenciales caben en el área inicial. Ajustar alto del video con object-fit contain, sin recortar contenido. Con menos fuentes mostrar las existentes, sin duplicar videos; con más, paginar de cuatro en cuatro. En móvil una columna con desplazamiento vertical normal. |
| RF-012-02 | Cada ficha muestra nombre, origen MP4, estado, reproducir/pausar y ampliar/detalle. Lista de plazas, reloj completo, simulación manual y diagnóstico van en detalle accesible. | No reservar la columna lateral de sesión por cámara ni desplegar visitas en el mosaico. Abrir/cerrar detalle conserva reproductor, posición, foco y sesión. Los errores y la falta de observación permanecen visibles en cada ficha; leyenda común accesible. |
| RF-012-03 | Reproducir un MP4 activa o reanuda su monitoreo automático con detecciones guardadas y tiempo normal. No aparece «Iniciar monitoreo» como paso previo. | Solo el gesto de reproducción inicia el POST de creación/reanudación; cargar la página o consultar estado no escribe. Sin análisis completo o zonas aptas, se reproduce como revisión, se informa el motivo y no se inicia YOLO ni se inventa ocupación. La solicitud de análisis continúa explícita y con permisos actuales. |
| RF-012-04 | Sesión y reloj independientes por fuente, creación idempotente y continuidad compatible con los registros anteriores. | Dos reproducciones concurrentes no crean dos sesiones automáticas. Reanudar usa el cursor guardado y lo informa. Pausa congela el reloj; buscar no consume tiempo ni salta observaciones. Tras buscar, Reproducir vuelve al cursor de monitoreo; «Revisar sin control de tiempos» queda como opción explícita en detalle. Finalizar no crea sesiones nuevas ni borra alertas; nuevo registro sigue siendo explícito. |
| RF-012-05 | Visitas vuelve a una sección propia accesible desde el lateral, con registro, salida, plazos e historial conservados. | Se reutilizan formularios, confirmación humana, SimulationSession, permisos y PDF. No sincronizar reloj de visitas con los cuatro reproductores. Enlaces antiguos `?source=…&visits=1&session=…` resuelven al nuevo contexto con comprobación de visibilidad, sin escrituras GET ni pérdida de sesión. |
| RF-012-06 | Monitoreo ofrece «Grabaciones» y «Cámara en vivo». Administrador configura el celular; guardia opera una fuente ya habilitada según 011. | Cámara detenida no se conecta por visitar la página. Configurar/conectar/iniciar/detener en vivo siguen siendo acciones explícitas; quitar el botón MP4 no suprime esos controles. Mostrar claramente origen en vivo, recepción reciente y estado; nunca reutilizar el reloj del MP4. |
| RF-012-07 | Paginación, ampliación y retirada de fichas no cruzan estados ni dejan reproductores invisibles avanzando. | Antes de cambiar página se pausa y persiste el último avance válido de las fuentes que salen; si falla se informa y no se afirma guardado. Cada ficha tiene IDs, selectores, canvas y cola de acciones propios. Conflicto de versión conserva el 409 y exige sincronizar, sin reintentos ciegos de escritura. |
| RF-012-08 | Mostrar sobre cada plaza su geometría guardada en rojo para Ocupado y verde para Libre estimado, con nombre/estado; resumen textual de espacios coherente con esos colores. | No sustituir polígonos de perspectiva por rectángulos de la imagen de ejemplo ni confundir caja YOLO con plaza. Sin observación usa estado neutro en tarjetas/texto, sin contorno verde/rojo. Leyenda compartida, detalle ampliable y etiquetas legibles; no inventar plazas ni datos. |
| RF-012-09 | Guardia: libres estimados, ocupados, sin observación y alertas pendientes de atención; Inicio incluye visitas sin salida registrada y avisos de plazo pendientes. | Monitoreo cuenta únicamente fuentes de la página/origen indicados, con desglose detección MP4/prueba manual; vivo separado. Inicio conserva contexto por fuente y alcance visible para el rol. Visitas siguen gestionándose aparte. Los contadores de alertas representan registros pendientes, no vehículos ni incidentes únicos inferidos. |
| RF-012-10 | Administrador: inventario de zonas de estacionamiento configuradas, cobertura de observación, porcentaje de ocupación observada por cámara, estado de fuentes/procesador, cola de análisis y actividad registrada. | Añadir usuarios/guardias activos y desglose de pendientes por tipo; conservar indicadores operativos compartidos. Comparación por cámara con origen y cursor/fecha visibles; sin sectores inventados ni total físico del recinto deducido de polígonos. Detalle de análisis fallidos en historial, sin convertir fallos viejos en averías actuales. |
| RF-012-11 | Métricas trazables, con denominadores y alcance explícitos, lectura sin mutaciones. | Aplicar las fórmulas y reglas de la sección «Contrato de métricas». Sin muestras válidas mostrar «Sin datos» para porcentajes, no 0 % ni disponibilidad completa. Actualización usa snapshots consistentes por fuente; errores/obsolescencia se indican y no se conservan cifras como actuales. |
| RNF-012-01 | Conservar accesibilidad y diseño petróleo/verde, tema automático, avisos globales, Perfil y permisos actuales. | Texto esencial de al menos 16 px y controles de al menos 44 px; teclado, foco visible, ampliación, claro/oscuro y 320/390 px sin desbordamiento horizontal de página. El objetivo de cuatro fichas no exige cuatro columnas en móvil ni reducir texto con zoom. |
| RNF-012-02 | Conservar contratos y datos; PostgreSQL obligatorio, sin inferencia ni lectura de stream en peticiones Django. | Endpoints actuales de MP4 y campos de respuesta se mantienen; cualquier operación nueva es aditiva. Conservar CSRF, actor activo, auditoría, sesiones, alertas, revisión humana y archivos privados. Cámara en vivo cumple todos los RF/RNF de 011. |
| RNF-012-03 | Carga acotada y estados honestos. | Como máximo cuatro decodificadores MP4 montados en el mosaico; metadata antes de reproducir y sin autoplay masivo. Consultas por ficha acotadas, sin reconstruir DOM/canvas en cada tick. Medir carga y fluidez; no declarar capacidad multicámara real ni precisión sin prueba. |
| RNF-012-04 | Separación de métricas por rol aplicada en servidor y accesibilidad de gráficos. | Las respuestas del guardia no contienen usuarios, actividad ajena restringida ni datos administrativos ocultos con CSS. Gráficos con tabla/texto equivalente, leyendas y valores; sin depender solo del color ni añadir bibliotecas remotas. Mantener autorización para fuentes deshabilitadas e historial. |

## Contrato de métricas

### Estados y denominadores

- Unidad: una zona habilitada `is_parking` de una fuente habilitada dentro del alcance solicitado; no contar zonas solo de entrada ni restringidas que no sean plaza. En vivo usar su modelo independiente. La misma zona se cuenta una vez con el estado de la sesión vigente compatible, nunca por cada sesión histórica.
- Por origen y conjunto: T = zonas incluidas, L = libres estimadas, O = ocupadas, D = sin observación. Debe cumplirse T = L + O + D. Sin sesión, estado ausente, revisión incompatible, análisis retirado o señal/inferencia caducada aportan D, no L. El inventario histórico/deshabilitado del administrador se muestra aparte y no cambia esos denominadores.
- Ocupación observada = O / (L + O) × 100; cobertura = (L + O) / T × 100. Si L + O = 0, ocupación «Sin datos»; si T = 0, cobertura «Sin zonas». Mostrar denominador y cobertura junto al porcentaje. Ejemplo de prueba ficticio: 3 ocupadas, 2 libres y 5 desconocidas → 60 % de las 5 observadas, cobertura 50 % de 10; no afirmar 60 % de ocupación física del recinto.
- No hay identidad de plaza física común entre cámaras: una plaza vista por dos fuentes puede tener dos polígonos. Por eso los totales son «zonas configuradas/observadas» y los gráficos por cámara; no se presenta la suma como capacidad física única ni se deduplica por nombre/proximidad inventados.
- MP4 muestra cursor y sesión; las fuentes no comparten necesariamente el mismo instante. Cualquier resumen de varias fuentes dice «Muestras de grabaciones, tiempos independientes». Prueba manual aparece separada y no participa en tasas de detección. Cámara en vivo se calcula aparte con frescura/fecha real de 011. No combinar los tres orígenes en un porcentaje global.

### Consultas y vigencia

- GET de dashboard/métricas es de solo lectura: no llama `observe_processing`, `observe_visits` ni `check_expiries`, que pueden escribir. Lee alertas ya persistidas; sus motores/feed POST mantienen la observación según contratos existentes. La hora de consulta no se presenta como hora de captura ni último resultado.
- MP4 pausado o fuera de la página conserva su muestra como «último estado guardado en mm:ss», no «en vivo» ni «cámara operativa». El backend actual no persiste un estado fiable de reproductor activo; no deducir reproducción por existencia de ParkingPlayback. En el mosaico solo el reproductor local puede anunciar que está reproduciendo.
- Al buscar en modo revisión sin control, ocultar colores de estado actual y contar esos espacios como sin observación en el resumen de esa vista. El Inicio puede mostrar el snapshot guardado con su cursor explícito; nunca aplicarlo al fotograma de inspección. Al detener/caducar vivo, las métricas actuales usan D y el historial conserva el último dato.
- Refrescar sin recargar ni robar foco. En Monitoreo derivar contadores de los mismos snapshots/versiones que el overlay para evitar divergencia. Inicio usa endpoint autenticado de lectura acotada, con payload diferente por rol y agregación en servidor. Una falla de actualización se anuncia y etiqueta los últimos valores como no actualizados.

### Indicadores por rol y actividad

Guardia: atención inmediata, plazas de sus fuentes habilitadas, alertas pendientes, visitas sin salida y avisos de plazo pendientes. Separar los distintos tipos de alerta; no confundir dos registros sobre una estancia con dos vehículos. Al contabilizar pendientes usar las mismas reglas de visibilidad/estado que las listas existentes, sin contar solamente los 20 elementos mostrados por el feed ni ejecutar sus observadores en GET.

Administrador: esos datos más inventario por cámara/origen, cobertura, gráfico de ocupación observada por cámara, trabajos en cola/en ejecución, disponibilidad del procesador cuando se pueda comprobar y actividad auditada reciente. Usuarios activos no significa conectados actualmente. Distinguir fuente configurada/habilitada, archivo reproducible y salud real de señal; no etiquetar todos los MP4 como cámaras «En línea».

Actividad muestra exclusivamente auditorías/alertas/transiciones que existan en registros, con su fecha y origen; no fabricar un historial «vehículo entró/salió» a partir del conteo. No incluir por ahora 98,9 % de disponibilidad, latencia promedio, ingresos económicos, tendencias horarias o sectores A/B/C de la captura: faltan mediciones o entidades que los sustenten. La tasa de ocupación no es una métrica de precisión de YOLO.

## Compatibilidad y reglas sustituidas

Propuesta para entrar en vigor solo tras aprobación e implementación:

- Sustituye la presentación de una sola fuente del plan 007 y de D-019. Conserva RF-007-01/02/03/05/07/08/09/12/13 y sus reglas de datos.
- RF-012-03/04 sustituyen únicamente el comportamiento de reproducción libre por defecto y el botón de inicio de RF-007-10/11. Se conserva la revisión sin tiempos como opción explícita. No se renumeran ni borran antecedentes.
- RF-012-05 sustituye la ubicación dentro de Monitoreo de RF-010-01 y el retorno contextual a esa pantalla de RF-010-05. Conserva registro compacto, salida, historia, evidencia, versiones y relojes de RF-010-02/03/04 y RNF-010-01/02.
- Una sesión manual previa no se convierte automáticamente en detección. Mostrar «Prueba manual guardada» y permitir continuarla desde detalle o crear explícitamente una automática nueva. Un cambio de zonas/análisis no reinicia sesiones silenciosamente: revisión sin tiempos y acción explícita para nuevo registro.

## Datos, permisos y reversión

El mosaico, las métricas calculadas y el traslado de visitas no requieren migración prevista. No se añade una tabla de métricas ni de sectores en este incremento. Para evitar creación duplicada se propone operación POST aditiva de asegurar sesión automática, bajo bloqueo por fuente, reutilizando las tablas existentes. No reutilizar sin protección `create`, que hoy crea una sesión en cada solicitud.

Vivo requiere los modelos aditivos definidos en 011, en la siguiente migración libre posterior a 0012, confirmada al implementar. Se conserva todo dato MP4, manual, visitas, alertas e historial. Antes de tocar operativa: respaldo privado, restauración en PostgreSQL separado y comparación de datos; la aprobación del alcance no elimina esas condiciones. Reversión funcional: deshabilitar vivo y revertir solo el código propio, conservando tablas e historial nuevos; no ejecutar migración inversa destructiva.

## Dependencias y aprobación

No falta una decisión de negocio para presentar esta propuesta: la ubicación de visitas y el inicio al reproducir fueron aclarados. App Android, endpoint efectivo y conectividad local siguen pendientes y se pedirán al llegar a la prueba física; ningún secreto por chat. La maqueta/juguetes puede no ser detectada por los pesos existentes. No entrenar ni cambiar modelo para ocultar ese límite.

La nueva solicitud sitúa el trabajo en Monitoreo/cámara; la dependencia documental antigua con el cuadro comparativo se sustituye por la aprobación única de este alcance. Una vez aprobado pueden avanzarse las tareas independientes del teléfono con datos sintéticos identificados. Sin dispositivo no se declarará concluida la prueba real ni aceptado el incremento.

[Plan](plan.md) · [Tareas](tasks.md) · [Validación](validation.md).
