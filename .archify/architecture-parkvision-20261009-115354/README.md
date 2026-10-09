# Diagramas de ParkVision IA

Abre `index.html` para explorar la colección. Los HTML funcionan de forma independiente y contienen SVG y los controles de Archify. Puedes exportar imágenes desde cada visor.

16 diagramas en los cinco modos: arquitectura, workflow, sequence, lifecycle y dataflow.

## Validación

Todos los diagramas tienen gates validate, deliver, check y browser-check aprobados con perfil showcase, sin errores ni advertencias. La validación de artefactos incluye los nueve controles de showcase. No se realizó revisión visual manual. Los avisos de recorrido largo que figuren en recibos son recomendaciones, no fallos.

El navegador automático midió claro a 1440×900, 1600×1000, 1920×1080 y 2048×1320, y oscuro en los extremos, junto con el estado de lectura estática.

`validation-receipts.json` conserva el SHA-256 de cada candidate.json y HTML, y la ruta del recibo completo y del control de navegador. Las identidades de esos archivos se comprobaron de nuevo al construir este índice.

## Fuentes

Se creó evidence-repo con una lista explícita de código y documentación; sin secretos ni datos operativos. El proyecto original y su historial no se modificaron para crear esta copia.

Commit original: `c8deb38fba2ccd5e9c230efefc3cd9984a4e8ade`. Copia local de evidencia: `cf820840afbbe5d3eb67c1cf3c92f992904c85cf`. Esta copia no fue publicada.

Los candidate.json corresponden a los diagramas finales. generate.py conserva la autoría inicial; los scripts de reparación documentan ajustes de composición. Para modificar un diagrama, edita su candidate.json y utiliza finalize con --repo-root evidence-repo y --quality showcase. Al cambiar un HTML con evidencia previa, usa un nuevo --out-dir.

## Inventario

| Diagrama | Tipo | HTML | JSON |
|---|---|---|---|
| Arquitectura general | architecture | [01-arquitectura.html](01-arquitectura/01-arquitectura.html) | [candidate.json](01-arquitectura/candidate.json) |
| Despliegue local | architecture | [02-despliegue-local.html](02-despliegue-local/02-despliegue-local.html) | [candidate.json](02-despliegue-local/candidate.json) |
| Despliegue declarado en Compose | architecture | [03-compose.html](03-compose/03-compose.html) | [candidate.json](03-compose/candidate.json) |
| Modelo de datos operativos | architecture | [04-modelo-operativo.html](04-modelo-operativo/04-modelo-operativo.html) | [candidate.json](04-modelo-operativo/candidate.json) |
| Acceso y permisos | workflow | [05-acceso-permisos.html](05-acceso-permisos/05-acceso-permisos.html) | [candidate.json](05-acceso-permisos/candidate.json) |
| Carga y reproducción de cámaras | workflow | [06-camaras.html](06-camaras/06-camaras.html) | [candidate.json](06-camaras/candidate.json) |
| Eliminación confirmada de cámaras | workflow | [07-eliminar-camara.html](07-eliminar-camara/07-eliminar-camara.html) | [candidate.json](07-eliminar-camara/candidate.json) |
| Arranque y supervisión local | workflow | [08-arranque.html](08-arranque/08-arranque.html) | [candidate.json](08-arranque/candidate.json) |
| Zonas y reglas de presencia | workflow | [09-zonas-reglas.html](09-zonas-reglas/09-zonas-reglas.html) | [candidate.json](09-zonas-reglas/candidate.json) |
| Solicitud y procesamiento YOLO | sequence | [10-secuencia-yolo.html](10-secuencia-yolo/10-secuencia-yolo.html) | [candidate.json](10-secuencia-yolo/candidate.json) |
| Avisos, consultas y revisión | sequence | [11-secuencia-avisos.html](11-secuencia-avisos/11-secuencia-avisos.html) | [candidate.json](11-secuencia-avisos/candidate.json) |
| Generación de reportes PDF | sequence | [12-secuencia-reportes.html](12-secuencia-reportes/12-secuencia-reportes.html) | [candidate.json](12-secuencia-reportes/candidate.json) |
| Estados del análisis de video | lifecycle | [13-estados-analisis.html](13-estados-analisis/13-estados-analisis.html) | [candidate.json](13-estados-analisis/candidate.json) |
| Revisión de alertas de presencia | lifecycle | [14-estados-alertas.html](14-estados-alertas/14-estados-alertas.html) | [candidate.json](14-estados-alertas/candidate.json) |
| Flujo de datos de video y detección | dataflow | [15-flujo-datos.html](15-flujo-datos/15-flujo-datos.html) | [candidate.json](15-flujo-datos/candidate.json) |
| Entrenamiento y validación opcionales | dataflow | [16-entrenamiento.html](16-entrenamiento/16-entrenamiento.html) | [candidate.json](16-entrenamiento/candidate.json) |

## Límites

Compose solo declara web y db. El entrenamiento opcional no se ejecutó para hacer estos diagramas. No se añaden RTSP, biometría, reservas o ocupación en vivo. Las capacidades futuras no se representan como implementadas.

El índice es una página de navegación; la validación Archify corresponde a los 16 HTML de diagramas.
