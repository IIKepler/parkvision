# ParkVision IA: estado funcional y decisiones técnicas

Fecha de revisión: **8 de octubre de 2026**. Documento de contexto para continuar el desarrollo y preparar un informe académico. Describe el código y el entorno local inspeccionados; no es una certificación de seguridad, precisión ni disponibilidad.

Actualización documental del 10 de octubre: [especificaciones](../specs/README.md), [decisiones](DECISIONES.md), [estado](ESTADO_PROYECTO.md) y [trazabilidad por requisito](TRAZABILIDAD.md) complementan esta síntesis. Versiones y mediciones de la fotografía original conservan su fecha del 8 de octubre. Las razones propuestas no se convierten automáticamente en decisiones confirmadas.

Actualización del 13 de octubre: zonas poligonales simples de 3 a 20 vértices además de rectángulos, editor por puntos/coordenadas y snapshots históricos. Shapely **2.1.2** añadido para topología/pertenencia; GEOS **3.13.1** observado; NumPy **2.5.2** ya existente se declara también para web. Migración aditiva 0009 aplicada tras respaldo autorizado. Backend 87 pruebas antes/115 ejecuciones después, UI escritorio/móvil/táctil y PDF verificados; no implica precisión YOLO ni validación en terreno. Detalle, límites y versiones de esta mejora en [validación 003](../specs/003-zonas-avisos-reportes/validation.md) y [dependencias](DEPENDENCIAS.md). También se conserva la interfaz Perfil/tema de spec 005.

## 1. Resumen del proyecto

Actualización del 14 de octubre, spec 006: zonas de entrada, categorías persona/vehículo con IDs locales ByteTrack, visitas confirmadas por guardia, duración minutos/horas, reloj MP4 compartido, salida manual, aviso visual de vencimiento y PDF. Dependencia nueva exacta **lap 0.5.13**; se conserva Ultralytics **8.4.157** y los pesos existentes. Se elige el tracker ya integrado en la biblioteca para evitar un algoritmo propio; no se usa reconocimiento de identidad. Frente a un temporizador desde el clic, el reloj MP4 permite repetir pruebas y no confunde fecha real con tiempo observado. Validación sintética: 121 pruebas base/135 finales y Edge 155; no demuestra precisión en piloto. [Uso](VISITAS.md), [decisiones](DECISIONES.md) y [evidencia](../specs/006-entradas-visitas-mp4/validation.md). Las descripciones históricas siguientes deben leerse con esta actualización.

ParkVision IA es un prototipo web local para apoyar la supervisión de estacionamientos privados. Integra administración de usuarios, videos MP4 como cámaras simuladas, detección local con YOLO, zonas de observación, alertas revisables y reportes PDF. Está orientado a administradores y guardias, incluidos usuarios mayores, con controles legibles, acceso simplificado y modos de día y noche.

**No existe todavía un sitio piloto.** Los MP4 permiten desarrollar y comprobar flujos, pero no equivalen a cámaras conectadas ni acreditan funcionamiento en terreno. La disponibilidad real de plazas, las reservas y la autorización individual de vehículos no están implementadas. Un lugar sin detecciones nunca se considera automáticamente libre.

La solución conserva los videos, pesos y resultados en infraestructura local. La preparación explícita de dependencias/modelos puede necesitar Internet; la aplicación no descarga pesos al arrancar ni utiliza inferencia en la nube.

### Cómo interpretar este documento

- **Implementado:** existe código que proporciona el comportamiento descrito.
- **Comprobado:** se ejecutó una prueba identificada; su alcance no se extiende a condiciones no ensayadas.
- **Pendiente:** no debe presentarse como función terminada ni resultado obtenido.
- **Justificación propuesta:** razonamiento técnico derivado de las necesidades y del código. No se afirma que se haya entrevistado al autor ni que existiera una comparación histórica de rendimiento entre todas las alternativas.

## 2. Funcionalidades actuales

| Módulo | Qué permite hacer | Alcance y límites |
|---|---|---|
| Acceso | Iniciar/cerrar sesión, cambiar contraseña, mostrar/ocultar contraseña, advertir mayúsculas y enfocar errores | Cierre por POST; sesión y validación en servidor; sin recuperación automática por correo |
| Usuarios | Crear, editar, activar/desactivar y restablecer contraseñas; buscar y filtrar | Administración restringida al rol administrador; protección frente a cambios administrativos incompatibles |
| Permisos | Separar administrador y guardia | El guardia consulta fuentes habilitadas y revisa alertas; no administra usuarios, fuentes, zonas ni solicita análisis |
| Configuración | Nombre de organización/estacionamiento y zona horaria | Un recinto; no es una plataforma multiempresa |
| Inicio | Resumen del estado disponible, fuentes, zonas y preparación | No inventa porcentajes de ocupación ni disponibilidad real sin observación |
| Cámaras simuladas | Cargar varios MP4, nombrarlos, indicar ubicación, editar, desactivar y retirar cuando esté permitido | Hasta 1 GiB por archivo; validación de extensión/cabecera/tamaño, no certificación de todos los códecs; no RTSP |
| Monitoreo | Reproducir videos, pausar, avanzar y repetir; ver recuadros sincronizados | El navegador reproduce el MP4; las detecciones visibles proceden de un análisis completado |
| Análisis | Solicitar, cancelar y volver a analizar; consultar cola, progreso y errores | Un trabajo activo por fuente; procesador separado; un reanálisis no exige volver a cargar el archivo |
| YOLO | Detectar autos, motos, buses, camiones y personas si el modelo contiene sus clases | Cajas y confianza, no identidad, patentes, seguimiento individual ni conteo de vehículos únicos |
| Zonas | Dibujar/editar rectángulos o polígonos de 3 a 20 puntos sobre un video, activar reglas y evaluar presencia | Coordenadas normalizadas; revisiones conservadas en evaluaciones; no ocupación física certificada |
| Alertas visuales | Registrar intervalos de presencia prolongada y de zona restringida | Resultados sobre la línea temporal del MP4, no detección en vivo |
| Avisos técnicos | Registrar procesamiento sin resultados y errores de análisis | Se observan al consultar desde una sesión abierta; no monitor autónomo con navegador cerrado |
| Panel superpuesto | Campana con contador, apertura ante aviso nuevo, fecha, fuente/zona, motivo, enlaces y sonido selectivo | No reserva columna; X, Escape o clic fuera cierran sin revisar/borrar; consultas cada 5 segundos, sujetas al navegador |
| Revisión humana | Confirmar/descartar alertas visuales con nota y reconocer avisos técnicos | Registra responsable y fecha; una confirmación no demuestra identidad ni autorización |
| Historial | Consultar acciones y eventos con filtros y paginación | Auditoría protegida frente a modificación mediante la aplicación; no equivale a registro inviolable frente al administrador de la base |
| Reportes | Filtrar y descargar PDF privado por análisis con resultados, zonas, revisiones y límites | ReportLab local; no reporte agregado de ocupación real, facturación o estadísticas de un piloto |
| Tema visual | Claro de 09:00 a 20:59 y oscuro de 21:00 a 08:59 | Hora local del equipo/navegador, no la configuración horaria del recinto; cambio manual hasta el siguiente límite |
| Entrenamiento local | Comprobar datasets, ejecutar ajuste de pesos y validar modelos por CLI | Existe el flujo; no se entrenó un nuevo modelo con datos reales propios ni se comprobó una mejora de precisión |

### Reglas de alertas y grado de implementación

| Evento | Condición actual | Aviso | Observación |
|---|---|---|---|
| Presencia prolongada | Presencia de vehículos según umbral configurable de zona | Visual | No prueba que sea el mismo vehículo durante todo el intervalo |
| Vehículo en zona restringida | Más de 30 segundos con restricción activa | Visual y tono breve | **Requiere revisión**: no hay autorización verificable para afirmar una infracción |
| Persona en zona restringida | Más de 5 segundos con restricción activa | Visual y tono breve | No se clasifica como intruso ni se identifica a nadie |
| Procesamiento sin resultados | Trabajo solicitado, en cola o activo, más de 30 segundos sin resultados según su estado | Visual y tono breve | Se conserva un incidente por tipo y análisis; una nueva entrega permite registrar resolución |
| Error de análisis | No se abre el archivo o falla el procesamiento | Visual, sin tono | Muestra el motivo disponible |
| Permanencia excedida de visita | Tiempo máximo registrado de una visita | **Pendiente** | Falta registro de visitas y asociación verificable |
| Cámara desconectada | Más de 15 segundos sin recibir imágenes de una fuente en vivo | **Pendiente** | Pausar o terminar un MP4 no significa desconexión |

El sonido requiere interacción del usuario para habilitar audio. Las alertas que ya existían al entrar no reproducen tonos atrasados. No se generan alertas de robo o accidente por detectar vehículos. Detalle: [AVISOS.md](AVISOS.md).

### Tema automático

Se aplica antes de cargar los estilos y se recalcula mientras la página permanece abierta, al volver a ella y al recuperar foco. Los navegadores pueden suspender temporizadores en segundo plano; al regresar se sincroniza nuevamente. El equipo debe tener hora y zona horaria correctas.

El botón claro/oscuro conserva una elección temporal entre páginas y pestañas hasta las siguientes 09:00 o 21:00. La antigua preferencia permanente no bloquea el horario. Si el almacenamiento está deshabilitado, la elección manual dura en la página actual y el horario sigue funcionando. No se consulta ubicación ni un servicio externo de hora. La zona horaria del recinto sigue controlando los registros del servidor y no se modifica con este ajuste.

## 3. Arquitectura y conexiones

```text
Navegador: plantillas HTML + CSS + JavaScript
  | sesión, formularios con CSRF, consultas de estado, rangos HTTP
  v
Uvicorn / Django (accounts, operations)
  |                     |
  | ORM / transacciones | entrega privada de archivos
  v                     v
PostgreSQL          Archivos locales MP4 / PDF generado al descargar
  ^
  | cola, resultados, heartbeat, evaluaciones
  |
Procesador analyze_videos (proceso independiente)
  | OpenCV -> Ultralytics YOLO -> PyTorch CPU/CUDA
  v
Pesos locales confiables; cajas/tiempos devueltos a PostgreSQL

Entrenamiento CLI independiente -> dataset local -> pesos candidatos
                                              -> validación y aprobación manual
```

1. El administrador carga un MP4; se guardan metadatos en PostgreSQL y el archivo bajo `MEDIA_ROOT`.
2. Una solicitud autenticada crea un `VideoAnalysis` en cola, sin ejecutar YOLO dentro de la petición web.
3. El procesador reclama el trabajo, lee muestras con OpenCV y ejecuta el modelo local. Un bloqueo asesor de PostgreSQL impide procesadores duplicados por base.
4. Guarda muestras, incluidas las vacías, con tiempos del video, cajas normalizadas y metadatos del modelo.
5. El navegador consulta resultados y sincroniza el canvas con la reproducción. No mantiene cajas antiguas sobre muestras vacías.
6. El motor de zonas evalúa presencia en rectángulos o polígonos y crea intervalos de alerta. Se usa el centro de la caja, incluido el borde; un hueco o ausencia interrumpe el intervalo.
7. El guardia revisa los avisos sin permanecer en Monitoreo. Las decisiones y exportaciones quedan auditadas.

`runlocal` coordina web y procesador, recoge estáticos y evita dejar solo uno de sus procesos propios activo si el otro falla. PostgreSQL debe estar iniciado. `runserver` inicia únicamente la web y no sustituye al procesador YOLO.

## 4. Organización del código y los datos

| Ubicación | Responsabilidad |
|---|---|
| `config/` | Configuración Django, rutas, ASGI/WSGI, conexión PostgreSQL y políticas HTTP |
| `accounts/` | Usuario personalizado, acceso, protección de intentos, formularios, permisos, servicios y pruebas |
| `operations/models.py` y `migrations/` | Entidades, restricciones, historial de cambios compatibles de esquema |
| `operations/video.py`, `analysis.py`, `vision.py` | Biblioteca/entrega de MP4, contratos de análisis e inferencia |
| `operations/zones_engine.py`, `zone_forms.py`, `zone_views.py` | Geometría, reglas, evaluaciones y revisión |
| `operations/notifications.py`, `reports.py` | Avisos técnicos y de zonas; generación PDF |
| `operations/management/commands/` | Arranque coordinado y procesador local |
| `templates/`, `static/` | Interfaz compartida, formularios, canvas, avisos, estilos y tema |
| `scripts/` | Preparación, PostgreSQL portátil, entrenamiento y comprobaciones de interfaz/repositorio |
| `docs/` | Alcance, trazabilidad, instalación, operación, validación y recuperación |
| `runtime/` | Videos, pesos, datasets, entrenamiento, logs, respaldos y resultados de QA; excluido de Git |

Entidades propias principales:

- `User` y `LoginThrottle`: cuentas/roles y limitación de intentos.
- `Installation`: único recinto y su configuración.
- `AuditEvent`: evento, actor, sujeto, fecha y detalles permitidos; no guarda contraseñas ni formularios completos.
- `VideoSource`: archivo, nombre, ubicación, tamaño, visibilidad y creador.
- `VideoAnalysis`: estado, progreso, tiempos, resolución, confianza, clases, dispositivo, versión y hash del modelo.
- `DetectionFrame`: muestra temporal y cajas JSON asociadas al análisis.
- `VisionWorker`: heartbeat del procesador.
- `ParkingZone`: fuente, rectángulo/vértices opcionales, regla, restricción, umbral y revisión.
- `ZoneEvaluation`: snapshot de la configuración evaluada, análisis y resultados.
- `PresenceAlert`: intervalo, estado y revisión humana.
- `ProcessingAlert`: motivo técnico, fecha, resolución y reconocimiento.

Las relaciones y restricciones evitan trabajos activos duplicados y evaluaciones repetidas de la misma revisión. Desde el cambio documentado el 9 de octubre, el administrador puede eliminar una cámara tras confirmar la pérdida permanente de video, análisis, detecciones, zonas, evaluaciones y alertas/revisiones. Se conserva la auditoría y no se borran PDF ya descargados; desactivar permite conservar los datos. El archivo se retira después del commit y puede quedar pendiente de limpieza si Windows lo mantiene bloqueado. Esto sustituye la protección de retiro anterior, sin cambiar el esquema. Las cajas JSON no son fotografías ni identificadores biométricos. Los MP4 no se almacenan como bloques binarios en tablas.

## 5. Versiones exactas del entorno revisado

Fuentes: `sys.version`, `pip list --format=json`, `SELECT version()`, `git --version`, navegador de QA, archivos `requirements*.txt`, `Dockerfile` y `compose.yaml`. Son versiones observadas/declaradas, **no afirmaciones de ser las últimas disponibles**. No se actualizaron paquetes para redactar este documento.

### Plataforma y dependencias principales

| Herramienta | Instalada/comprobada localmente | Declarada en el proyecto | Uso |
|---|---|---|---|
| Python | **3.12.4**, Windows AMD64 | Familia 3.12; Docker `3.12.13-slim-bookworm` | Lenguaje del servidor, scripts y visión |
| PostgreSQL | **17.11**, Windows x86-64 | Compose `17.11-bookworm` | Datos, integridad, transacciones, cola y bloqueo del procesador |
| Django | **5.2.17** | 5.2.17 | Framework web, ORM, formularios, sesiones y migraciones |
| psycopg / psycopg-binary | **3.3.5 / 3.3.5** | 3.3.5 / 3.3.5 | Adaptador PostgreSQL |
| Uvicorn | **0.53.0** | 0.53.0 | Servidor ASGI |
| WhiteNoise | **6.12.0** | 6.12.0 | Archivos estáticos locales versionados/comprimidos |
| python-dotenv | **1.2.3** | 1.2.3 | Configuración desde entorno y `.env` privado |
| ReportLab | **4.4.3** | 4.4.3 | Generación de PDF |
| Pillow | **12.3.0** | 12.3.0 | Soporte de imágenes |
| Ultralytics | **8.4.157** | 8.4.157 | Ejecución, entrenamiento y validación de YOLO |
| PyTorch | **2.11.0+cu128** | 2.11.0 y elección explícita del índice CPU/CUDA | Motor tensorial; variante CUDA 12.8 instalada |
| torchvision | **0.26.0+cu128** | 0.26.0 y elección explícita del índice CPU/CUDA | Utilidades de visión compatibles con PyTorch |
| OpenCV Python | **5.0.0.93** | 5.0.0.93 | Decodificación/muestreo de MP4 y fixtures |
| NumPy | **2.5.2** | 2.5.2 | Arreglos numéricos e imágenes |
| Playwright | **1.62.0** | 1.62.0 en requisitos UI | Automatización de navegador |
| Edge | **154.0.4258.62** | Canal `msedge`; no versión fijada | Navegador de las comprobaciones actuales |
| Ruff | **0.16.7** | 0.16.7 | Análisis estático y convenciones |
| Coverage | **7.16.1** | 7.16.1 | Herramienta de cobertura; instalarla no equivale a medir cobertura |
| pypdf | **6.10.0** | 6.10.0 | Verificación del texto/páginas de reportes en pruebas |
| Git | **2.53.0.windows.2** | No fijado | Control de versiones; existen cambios locales sin commit |

**Diferencias relevantes:** Python local y Docker no tienen el mismo parche. Los sufijos `+cu128` identifican la variante instalada de PyTorch/torchvision; no se ha verificado con ello un CUDA Toolkit global ni la versión del controlador. Docker declara imágenes, pero este trabajo no ejecutó ni certificó el despliegue en contenedores. Las etiquetas de imagen no están fijadas por digest.

HTML, CSS y JavaScript se ejecutan directamente en el navegador; no hay una versión npm de estos estándares. No se usa React/Vue ni un build frontend Node para la aplicación. La compatibilidad se demuestra con el navegador ensayado, no con una supuesta versión de "HTML instalada".

Un cliente SQL de escritorio (por ejemplo DBeaver o pgAdmin) **no es el motor PostgreSQL** ni una dependencia necesaria de ejecución del proyecto. Su producto/versión local no se verificó aquí y no se atribuye una versión a partir de una captura de pantalla. La versión de Docker Engine/Compose tampoco se verificó; `docker` no estaba disponible en PATH en esta revisión.

### Otras dependencias fijadas y observadas

| Paquete | Versión declarada e instalada |
|---|---|
| asgiref | 3.12.1 |
| sqlparse | 0.6.0 |
| tzdata | 2026.4 |
| typing_extensions | 4.16.0 |
| click | 8.5.0 |
| h11 | 0.16.0 |
| charset-normalizer | 3.5.1 |
| colorama (Windows) | 0.4.6 |
| pyee (QA UI) | 13.0.1 |
| greenlet (QA UI) | 3.5.6 |

El entorno incluye dependencias transitivas adicionales de visión, como PyYAML 6.0.3, matplotlib 3.11.2 y ultralytics-thop 2.1.6. **No es un lock completo de todas las dependencias transitivas.** Para comparar otro equipo, capturar su inventario con `pip list --format=json` y revisar compatibilidad, no asumir igualdad porque coincidan solo Django y Python.

### Modelo y equipo de visión

- Pesos locales: **YOLO26s**, archivo `yolo26s.pt`; esta denominación no es la versión del paquete Ultralytics.
- SHA-256 del archivo comprobado en esta revisión: `646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b`.
- Configuración inicial del código: entrada 1280, confianza 0.35 y muestreo de hasta 5 imágenes por segundo de video. No significa 5 cámaras ni rendimiento garantizado en tiempo real.
- La validación previa documentó ejecución en **NVIDIA RTX 3050 Ti Laptop GPU**. No se realizó un nuevo benchmark de GPU en este cambio de tema.
- Existen variantes CPU y CUDA; comparar exactitud exige iguales pesos/datos/parámetros, y comparar rendimiento exige identificar hardware y condiciones.

## 6. Comparación y justificación de herramientas

Estas comparaciones son **cualitativas**, basadas en necesidades y documentación oficial. Las alternativas no se instalaron ni se midieron. Sus versiones exactas no se inventan: salvo la rama documental indicada, no se seleccionó una versión candidata. Para un experimento futuro habrá que fijar versión, configuración, dataset, hardware y criterios antes de medir.

### Base de datos

| Opción | Ventajas para el contexto | Coste o ajuste necesario | Decisión razonada |
|---|---|---|---|
| PostgreSQL 17.11 (utilizado) | Datos relacionales, transacciones, restricciones y JSON; el código ya utiliza bloqueo asesor y bloqueos de filas | Requiere iniciar/administrar un servidor, respaldarlo y verificar recuperación | Encaja con usuarios, fuentes, análisis y auditoría relacionados, escritos por web y procesador |
| SQLite (alternativa, versión no seleccionada) | Base embebida sencilla, sin servicio separado | Su modelo de un escritor simultáneo y la ausencia del contrato PostgreSQL actual obligan a revisar coordinación y pruebas | Útil para otros prototipos, pero no es un sustituto directo de esta implementación |
| MySQL/InnoDB (referencia documental 8.4, parche no seleccionado) | Motor relacional transaccional válido | Cambiar motor exige adaptar y verificar bloqueos, restricciones, migraciones y consultas | No se demostró una carencia que justifique migrar lo que ya funciona |
| MongoDB (alternativa, versión no seleccionada) | Modelado documental flexible | Habría que rediseñar el acceso a datos y la integridad que hoy expresan modelos/migraciones relacionales | Guardar cajas JSON no justifica por sí solo sustituir la base relacional |

PostgreSQL describe sus capacidades relacionales y de integridad en su [documentación oficial](https://www.postgresql.org/about/). SQLite documenta su propósito embebido y su límite de un escritor simultáneo en [cuándo usar SQLite](https://www.sqlite.org/whentouse.html). MySQL documenta las transacciones de InnoDB en [su manual 8.4](https://dev.mysql.com/doc/refman/8.4/en/innodb-introduction.html). MongoDB explica su enfoque en [modelado documental](https://www.mongodb.com/docs/manual/data-modeling/). La preferencia para ParkVision es una inferencia de sus requisitos, no una clasificación universal de motores.

### Programación, web e interfaz

| Elección utilizada | Alternativa considerada conceptualmente | Justificación propuesta y contrapartida |
|---|---|---|
| Python 3.12.4 | Otro lenguaje para web y un servicio Python separado para visión | El servidor y YOLO comparten lenguaje, entorno y modelos de datos; reduce integración en este prototipo. No demuestra superioridad universal de velocidad |
| Django 5.2.17 | FastAPI o un microframework con componentes adicionales | Ya integra ORM, migraciones, formularios y autenticación; evita construir toda esa base para una app administrativa. FastAPI sería relevante para una solución centrada en API, pero migrar requeriría integrar/conservar los contratos actuales |
| Plantillas Django + JavaScript/CSS local | SPA con framework frontend separado | Mantiene formularios y permisos cerca del servidor y evita un segundo build. A cambio, interacciones complejas requieren JavaScript específico y pruebas de navegador |
| Uvicorn + ASGI | Otro servidor compatible | Está integrado con la entrega asíncrona de MP4 y el arranque local. No se ha hecho una comparación de carga entre servidores |
| WhiteNoise | Servidor de estáticos externo | Resuelve los estáticos de este despliegue local con una pieza menos; no sirve como endpoint público para videos privados |
| ReportLab 4.4.3 | Impresión del navegador o conversión HTML a PDF | Permite exportación consistente en servidor, tablas y paginación sin servicio externo. Requiere mantener el diseño PDF en código |

Django documenta el [ORM y las plantillas](https://docs.djangoproject.com/en/5.2/intro/overview/) y su [autenticación integrada](https://docs.djangoproject.com/en/5.2/topics/auth/). FastAPI describe su orientación y prestaciones en [Features](https://fastapi.tiangolo.com/features/). ReportLab documenta su generación programática en la [introducción oficial](https://docs.reportlab.com/reportlab/userguide/ch1_intro/). Las comparaciones de esfuerzo son razonamiento sobre este repositorio, no tiempos de desarrollo medidos.

### Visión, ejecución local y pruebas

| Decisión | Motivo propuesto | Límite/contrapartida |
|---|---|---|
| YOLO26s mediante Ultralytics 8.4.157 | Partir de detección preentrenada y poder ajustar con datos propios | Requiere anotaciones y evaluación del dominio; modelo genérico puede omitir vehículos cenitales |
| PyTorch CUDA local | Aprovechar la GPU ya documentada sin enviar videos fuera del recinto | Memoria, controlador y compatibilidad de wheels condicionan el uso; CPU no tiene rendimiento medido |
| OpenCV | Leer y muestrear videos dentro del proceso de visión | La compatibilidad depende del contenedor/códec; extensión MP4 no garantiza decodificación |
| Procesador separado y cola PostgreSQL | Evitar que una petición web tenga que cargar/ejecutar el modelo | Diseño de procesador único actual; no demuestra escalado a muchas cámaras |
| No añadir Redis/Celery ahora | La cola implementada cubre el flujo local actual y evita servicios adicionales | Reconsiderar solo con requisitos medidos de concurrencia, recuperación y volumen |
| MP4 como simulación | Permite pruebas repetibles sin sitio piloto | No reproduce por sí solo desconexiones, cambios de iluminación ni condiciones de cámara en vivo |
| Playwright + pruebas Django/PostgreSQL | Verificar navegador y contratos reales del motor elegido | Pruebas funcionales no reemplazan evaluación de IA, pruebas con mayores ni auditoría de seguridad |

El flujo de entrenamiento se apoya en la [documentación oficial de Ultralytics](https://docs.ultralytics.com/modes/train/). La elección de tamaño de modelo es provisional: se debe comparar con datos anotados y presupuesto de cómputo, no solo por apariencia de los recuadros.

### Redacción propuesta para el informe

> Se seleccionó una arquitectura local basada en Python, Django y PostgreSQL para integrar administración, trazabilidad y procesamiento visual sin recurrir a inferencia remota. Django proporciona componentes de autenticación, formularios y persistencia que permiten concentrar el desarrollo en los flujos del estacionamiento. PostgreSQL mantiene las relaciones e integridad entre usuarios, videos, análisis y alertas, y coordina el procesador independiente. La integración de YOLO mediante Ultralytics y PyTorch permite reutilizar un detector preentrenado y preparar su ajuste con datos propios. Los MP4 se emplean como fuentes simuladas reproducibles debido a la ausencia de un sitio piloto. Estas decisiones justifican la viabilidad del prototipo, pero no acreditan precisión, tiempo real ni disponibilidad operativa sin evaluación posterior.

Este párrafo debe ser revisado por el autor antes de presentarlo como motivación personal. No significa que se hayan probado y descartado todas las alternativas de las tablas.

## 7. Seguridad, privacidad y licencias

- Sesiones Django, autorización en servidor, formularios con CSRF y logout por POST. No se basa la seguridad en ocultar botones.
- Contraseñas con validadores y mínimo configurado de 12 caracteres; limitación de 5 fallos con bloqueo temporal de 300 segundos por cuenta normalizada. No se debe publicar ninguna credencial de prueba u operación.
- Configuración de cookies seguras/HTTPS fuera del modo HTTP local; cabeceras CSP, protección contra framing y respuestas privadas sin caché. No implica que toda la red local esté configurada o auditada.
- Los videos se entregan por una ruta autenticada con rangos HTTP. No existe un `/media/` público equivalente.
- Guardias solo ven fuentes habilitadas y zonas permitidas. Las revisiones conservan responsables y fechas.
- Secretos, evidencias, modelos, respaldos y datasets quedan fuera de Git. El esquema de auditoría no guarda contraseñas ni POST completos.
- No hay reconocimiento facial, biometría, lectura de patentes ni identificación automática de intrusos. No se interpreta una pérdida de observación como espacio libre.
- Código propio: licencia aún no asignada. Ultralytics/pesos: condiciones documentadas en [VISION.md](VISION.md), con revisión de términos oficiales necesaria antes de distribución o explotación. Este documento no concede licencias ni constituye asesoría legal.
- Campana SVG de Lucide: aviso ISC conservado localmente. No carga un CDN.
- Antes de migraciones: respaldo y recuperación en otra base, con verificación previa al cambio de configuración. No restaurar sobre datos activos ni reinicializar para resolver errores.

## 8. Verificación y calidad: qué se puede afirmar

Consultar [VALIDACION.md](VALIDACION.md) para el registro por fecha. Esta revisión obtuvo **79 pruebas Django aprobadas antes y después contra PostgreSQL**, sin modificar el esquema. También pasaron el comprobador de horarios, la suite completa de interfaz, Ruff y `pip check`; las capturas automáticas de acceso/panel claro/oscuro se revisaron visualmente. No hubo errores JavaScript en las suites ejecutadas.

| Evidencia | Qué acredita | Qué no acredita |
|---|---|---|
| Pruebas Django de acceso, video, análisis, zonas, avisos, entrenamiento y arranque | Contratos, permisos, CSRF, estados, deduplicación, revisión y errores en los casos ensayados | Ausencia total de defectos o seguridad certificada |
| `scripts/check_video_ui.py` | Login, claro/oscuro, tamaños, videos, recuadros, reanálisis, avisos, revisión y descarga PDF con fixtures | Precisión YOLO en terreno |
| `scripts/check_theme_ui.py` | 09:00/21:00, medianoche, cambio sin recarga, elección temporal, pestañas, suspensión y almacenamiento bloqueado | Exactitud del reloj físico del equipo |
| MP4 operativo documentado anteriormente: 45 s y 225 muestras | Ejecución del modelo y persistencia local | Conteo correcto de todos los autos, mAP, recall o tiempo real |
| CLI de entrenamiento comprobada con datos sintéticos | Validación de etiquetas/dataset y preparación del flujo | Entrenamiento completo o mejora medida de pesos |
| PDF comprobado mediante pypdf y render histórico | Contenido/paginación en ejemplos de prueba | Reportes operativos de un recinto real |

No se ha medido aquí un porcentaje de cobertura, capacidad máxima de cámaras, disponibilidad, reducción de incidentes ni satisfacción de adultos mayores. El audio se comprobó a nivel del navegador; no se midió volumen físico de altavoces. La restauración completa de respaldo y el despliegue Docker de visión siguen sin validación completa documentada.

## 9. Entrenamiento y mejora de YOLO

El procedimiento detallado está en [ENTRENAMIENTO.md](ENTRENAMIENTO.md). Resumen:

1. Reunir videos propios/autorizados y diversos en iluminación, perspectiva, oclusión y densidad.
2. Extraer y etiquetar manualmente ejemplos. Una predicción del modelo no es verdad de referencia sin revisión.
3. Separar videos/sesiones completos entre entrenamiento, validación y prueba para evitar fuga de información. El comprobador detecta duplicados exactos, no escenas casi iguales.
4. Ejecutar `scripts/train_vision.py check`, después `train`, y finalmente `validate` sobre el conjunto de prueba reservado.
5. Comparar precisión, recall, mAP y errores por clase, escenario y eventos completos; conservar pesos, hashes y parámetros de cada ejecución.
6. Aprobar manualmente un candidato y cambiar `PARKVISION_MODEL_PATH` fuera de un análisis activo. Conservar la ruta/modelo anterior para recuperar el comportamiento previo.

No se sustituyen pesos automáticamente. Un dataset remapeado a cinco clases no puede compararse directamente con métricas de pesos COCO de 80 clases sin mapeo explícito. Entrenar y analizar simultáneamente puede competir por la GPU. Con pocos videos, incluso un buen resultado de validación puede no generalizar a otro estacionamiento.

## 10. Pendientes prioritarios para continuar

1. Conseguir un conjunto autorizado y etiquetado representativo, aunque inicialmente no exista un piloto permanente.
2. Medir detector y reglas por separado: cajas correctas, falsos avisos, omisiones y duración de eventos.
3. Diseñar registros verificables de visitas/autorizaciones antes de afirmar ocupación no autorizada o permanencia excedida.
4. Integrar captura en vivo y estados explícitos de fuente antes de activar la regla de cámara sin imágenes.
5. Modelar plazas y observación estable distinguiendo ocupado, libre, reservado y no observado.
6. Validar ergonomía con guardias mayores en turnos diurnos/nocturnos; no confundir controles grandes con validación de usabilidad.
7. Probar recuperación completa, retención de evidencias, límites de almacenamiento y operación con fallos.
8. Evaluar monitor independiente del navegador, reportes agregados y capacidad de múltiples cámaras solo con requisitos definidos.
9. Resolver licencias y condiciones de distribución antes de publicar; mantener privacidad de videos y datos personales.

## 11. Reproducibilidad y uso como contexto

Desde la raíz del proyecto, en el entorno preparado:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip list --format=json
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe manage.py test accounts operations --noinput
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
.\.venv\Scripts\python.exe scripts/check_theme_ui.py
.\.venv\Scripts\python.exe scripts/check_video_ui.py
```

Las pruebas de servidor/UI requieren PostgreSQL y permisos para crear su base de prueba separada. Las de navegador usan Edge instalado y requisitos UI; no descargan un navegador al ejecutarse. No correr dos suites que creen la misma base de prueba simultáneamente. Los resultados y capturas quedan en `runtime/ui/`, no en la base operativa.

Para iniciar la aplicación preparada: `python manage.py runlocal` con el Python del entorno virtual y PostgreSQL activo. Ver [INSTALACION.md](INSTALACION.md), [VISION.md](VISION.md) y [RECUPERACION.md](RECUPERACION.md). Estos comandos no sustituyen la preparación inicial ni autorizan cambios de esquema o actualizaciones de paquetes.

Para comparar una instalación futura, registrar fecha, sistema operativo, CPU/GPU, controlador, versiones completas, hash de pesos, dataset, parámetros, comandos y resultados. Cambiar una sola variable cuando se quiera atribuir una diferencia a una herramienta. No se recomienda actualizar todo simultáneamente sin respaldo y pruebas.

Al compartir este Markdown con ChatGPT, sirve como contexto descriptivo. No adjuntar `.env`, contraseñas, cookies, respaldos, videos privados ni logs con datos personales. Pedir que cualquier propuesta diferencie lo ya implementado de lo pendiente y respete permisos, contratos y migraciones. Este documento no reemplaza revisar el código antes de implementar cambios.

## 12. Fuentes del estado del proyecto

- Código: `accounts/`, `operations/`, `config/`, `templates/`, `static/` y `scripts/`.
- Versiones: requisitos fijados, imágenes declaradas e inventario local consultado el 8 de octubre de 2026.
- Alcance: [ALCANCE.md](ALCANCE.md), [TRAZABILIDAD.md](TRAZABILIDAD.md).
- Funciones: [ZONAS.md](ZONAS.md), [AVISOS.md](AVISOS.md), [VISION.md](VISION.md), [ENTRENAMIENTO.md](ENTRENAMIENTO.md).
- Evidencia de pruebas: [VALIDACION.md](VALIDACION.md). Los apartados antiguos describen su incremento histórico, no deben interpretarse como estado actual de todos los módulos.
- Las fuentes externas citadas junto a cada comparación explican capacidades generales; las versiones instaladas se obtuvieron del equipo, no de páginas de descarga.
