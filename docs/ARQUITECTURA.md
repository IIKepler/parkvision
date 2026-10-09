# Arquitectura del proyecto

## En pocas palabras

ParkVision IA está pensado como una aplicación web local para administrar un estacionamiento. La idea es separar claramente cuatro partes:

1. La interfaz que usa el administrador o el guardia.
2. La lógica que controla usuarios, permisos y configuración.
3. La base de datos que guarda información importante.
4. El procesador local de MP4 y detección YOLO, independiente del web.

## Cómo se ve hoy

El sistema actual funciona como una aplicación web sencilla, con Django como base principal.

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

### 2. Base de datos

Se usa PostgreSQL para guardar:

- usuarios,
- roles,
- configuración del estacionamiento,
- eventos del sistema,
- registros de actividad.

Esto ayuda a que la información esté organizada y sea fácil de auditar.

### 3. Roles y permisos

Hay dos tipos de usuarios principales:

- administrador,
- guardia.

Cada uno tiene acceso según su función, y la app revisa esos permisos cada vez que se realiza una acción.

### 4. Auditoría

Todo lo importante queda registrado para saber:

- quién lo hizo,
- cuándo,
- qué cambió,
- si la acción se permitió o no.

Esto permite mantener orden y evitar cambios accidentales.

## Qué viene después

### Reproducción local del incremento 02

PostgreSQL guarda los metadatos de `VideoSource`. Los archivos se guardan bajo `MEDIA_ROOT` (por defecto `runtime/evidence`); Compose usa un volumen persistente separado. No existe acceso público directo a esos archivos.

Django comprueba sesión y permisos en cada solicitud y entrega bloques mediante un iterador asíncrono con rangos HTTP. El navegador decodifica y reproduce; la aplicación web no ejecuta inferencia ni transcodificación.

La cabecera y extensión del contenedor y el tamaño se comprueban al cargar. Esto no certifica los códecs ni el contenido completo: los errores de reproducción se muestran en cada fuente.

### Análisis local del incremento 03

El comando `analyze_videos` corre separado de Uvicorn. Toma la cola `VideoAnalysis`, decodifica MP4 con OpenCV, ejecuta YOLO localmente y guarda `DetectionFrame` en PostgreSQL. El navegador consulta resultados mediante endpoints autenticados y dibuja un canvas sincronizado. Un bloqueo asesor impide procesadores duplicados; cada lote verifica el estado para respetar cancelaciones. Ver [VISION.md](VISION.md).

Siguen pendientes:

- flujo en vivo RTSP,
- detección de ocupación,
- reglas por zona u horario,
- alertas y validación humana,
- historial operativo más completo.

La idea es que la parte visual se ejecute por separado de la aplicación web, pero que ambos compartan la misma base de datos para mantener un historial consistente.

## Importante

La versión actual no se trata de detectar personas de forma invasiva ni de identificar a nadie. La solución se mantiene bajo un enfoque local, seguro y respetuoso.
