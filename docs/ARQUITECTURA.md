# Arquitectura del proyecto

## Detección en las cuatro cámaras en vivo · 08-12-2026

El supervisor captura MJPEG por cámara y reparte los turnos de un proceso YOLO compartido. Conserva el último fotograma disponible de cada cámara y una sola solicitud de inferencia en curso. El resultado de la cámara 1 alimenta su sesión de plazas y alertas. Para los canales 2 a 4 se publica un archivo temporal por canal con la revisión, el instante de captura, las detecciones y el JPEG original. Django comprueba la revisión y la vigencia antes de entregar el resultado al navegador autenticado. [Operación del mosaico](MONITOREO_MOSAICO_VIVO.md).

## Extensión 007 · 17-10-2026

ParkingZone incorpora plaza/visitas/límite. ParkingPlayback fija polígonos y cronología estimada desde DetectionFrame; el web no ejecuta inferencia. parking.py aplica confirmación temporal, huecos desconocidos y reloj vinculado al MP4; parking_views serializa comandos por fuente y versión. ParkingExpiry deduplica por sesión/plaza/permanencia y se integra en el feed local. Las sesiones de entradas 006 siguen independientes. La eliminación confirmada de zona retira solo su parte de las sesiones nuevas; la de cámara usa cascada. Monitoreo selecciona una fuente por vez; CSS/JS locales, sin nuevos servicios ni dependencias. Migración 0012 aditiva.


Estado consolidado el 10 de octubre de 2026 por inspección documental de la base `089a4d6`. Esta actualización no cambia código ni ejecuta pruebas funcionales. Especificaciones y contratos detallados en [specs](../specs/README.md).

Extensión del 14 de octubre, spec 006: el worker agrega IDs locales ByteTrack a DetectionFrame sin retirar claves existentes; la evaluación de zona produce EntryEvent por transición del centro al interior. La web administra SimulationSession (reloj MP4 compartido y evaluaciones fijadas), Visit (confirmación/plazo/salida manual) y VisitAlert (un aviso por visita). `visits.py` concentra transacciones y tiempo; `visit_views.py` añade `/visitas/`, el feed existente observa vencimientos y el PDF por análisis incluye visitas. No hay nuevo servicio, cola externa, cámara en vivo ni inferencia en web. Migración 0011 aditiva; recuperación en [RECUPERACION](RECUPERACION.md).

## En pocas palabras

ParkVision IA está pensado como una aplicación web local para administrar un estacionamiento. La idea es separar claramente cuatro partes:

1. La interfaz que usa el administrador o el guardia.
2. La lógica que controla usuarios, permisos y configuración.
3. La base de datos que guarda información importante.
4. El procesador local de MP4 y detección YOLO, independiente del web.

## Cómo se ve hoy

El sistema funciona como una aplicación Django local con PostgreSQL y un procesador de visión independiente. Este esquema simplifica solo la capa web; los flujos de video, evaluación y entrenamiento se describen debajo.

```mermaid
flowchart LR
    B[Usuario en la red local] --> W[Aplicación web]
    W --> A[Login, permisos y roles]
    W --> D[(Base de datos PostgreSQL)]
    W --> T[Pantallas y registros]
```

## Componentes principales

### 1. Aplicación web

La app muestra pantallas para:

- iniciar sesión,
- crear y gestionar usuarios,
- cambiar la configuración de la organización,
- revisar historial y auditoría.
- cargar/reproducir MP4 y solicitar análisis según permisos,
- configurar zonas, revisar avisos y exportar PDF por análisis.

### 2. Base de datos

Se usa PostgreSQL para guardar:

- usuarios,
- roles,
- configuración del estacionamiento,
- eventos del sistema,
- registros de actividad.
- fuentes, trabajos de análisis y muestras de detección,
- zonas y snapshots de evaluaciones,
- alertas visuales/técnicas y revisiones humanas.

Esto ayuda a que la información esté organizada y sea fácil de auditar.

### 3. Roles y permisos

Hay dos tipos de usuarios principales:

- administrador,
- guardia.

Cada uno tiene acceso según su función, y la app revisa esos permisos cada vez que se realiza una acción.

### 4. Auditoría

Las acciones contempladas por la aplicación se registran para consultar:

- quién lo hizo,
- cuándo,
- qué cambió,
- eventos de acceso y cambios auditados.

Esto aporta trazabilidad, pero no implica que todo intento denegado quede auditado ni que la base sea inviolable frente a su administrador.

## Flujos implementados

### Reproducción local del incremento 02

PostgreSQL guarda los metadatos de `VideoSource`. Los archivos se guardan bajo `MEDIA_ROOT` (por defecto `runtime/evidence`); Compose usa un volumen persistente separado. No existe acceso público directo a esos archivos.

Django comprueba sesión y permisos en cada solicitud y entrega bloques mediante un iterador asíncrono con rangos HTTP. El navegador decodifica y reproduce; la aplicación web no ejecuta inferencia ni transcodificación.

La cabecera y extensión del contenedor y el tamaño se comprueban al cargar. Esto no certifica los códecs ni el contenido completo: los errores de reproducción se muestran en cada fuente.

### Análisis local del incremento 03

El comando `analyze_videos` corre separado de Uvicorn. Toma la cola `VideoAnalysis`, decodifica MP4 con OpenCV, ejecuta YOLO localmente y guarda `DetectionFrame` en PostgreSQL. El navegador consulta resultados mediante endpoints autenticados y dibuja un canvas sincronizado. Un bloqueo asesor impide procesadores duplicados; cada lote verifica el estado para respetar cancelaciones. Ver [VISION.md](VISION.md).

### Zonas, avisos y reportes del incremento 04

`ParkingZone` define rectángulos o polígonos de 3 a 20 vértices sobre fuentes MP4. `ZoneEvaluation` conserva configuración, contorno y revisión. Los campos opcionales `vertices` (migración 0009) mantienen el contrato rectangular `bounds`; NULL significa rectángulo. Shapely valida topología y evalúa el centro de la caja dentro del polígono, incluido el borde; la envolvente no decide pertenencia. El procesador calcula intervalos sobre muestras persistidas y genera `PresenceAlert`; no convierte ausencia de detección en libre ni sigue identidades. Las reglas restringidas distinguen persona y vehículo, con revisión humana. [Spec 003](../specs/003-zonas-avisos-reportes/spec.md).

`notifications.py` observa incidentes de trabajos solicitados al consultar el feed autenticado y conserva `ProcessingAlert`. El navegador consulta cada cinco segundos y muestra una campana/panel superpuesto, con sonido selectivo habilitado por el usuario. Cerrar el panel no reconoce la alerta. No existe monitor independiente para navegador cerrado.

`reports.py` genera PDF local por análisis mediante ReportLab; las vistas comprueban visibilidad antes de descargar y registran la exportación. Contiene resultados de pruebas sobre MP4, no ocupación certificada ni reportes de un sitio piloto.

### Acceso y presentación

`accounts` mantiene autenticación, administración y roles; `templates/base.html` comparte navegación y avisos. CSS/JavaScript son locales, sin Tailwind ni compilación Node. El tema usa el reloj del equipo: claro 09:00-20:59, oscuro 21:00-08:59; elección manual hasta el próximo límite. La zona horaria del recinto sigue aplicada a los registros. [Spec 001](../specs/001-acceso-y-tema/spec.md).

### Entrenamiento independiente

`scripts/train_vision.py` comprueba datasets y ofrece train/validate sobre pesos locales; no sustituye el modelo operativo. Datos/pesos/resultados quedan fuera de Git. Existe el flujo, pero falta ejecución completa sobre datos propios y evaluación de precisión. [Spec 004](../specs/004-entrenamiento-y-evaluacion/spec.md).

## Pendientes reales

- flujo en vivo RTSP,
- detección de ocupación,
- visitas, autorizaciones verificables y permanencias de visitas,
- alertas de desconexión en vivo y monitor sin navegador,
- precisión con anotaciones, usabilidad en terreno y capacidad multicámara,
- retención, reportes agregados y recuperación integral ensayada.

La parte de inferencia ya se ejecuta separada de la web y comparte PostgreSQL. Las propuestas futuras se conservan en [ROADMAP](ROADMAP.md), no como componentes implementados.

## Importante

La versión actual no se trata de detectar personas de forma invasiva ni de identificar a nadie. La solución se mantiene bajo un enfoque local, seguro y respetuoso.
