# Dependencias y licencias

Esta sección explica de forma simple qué herramientas usa el proyecto y qué hay que cuidar antes de compartirlo o usarlo en un entorno real.

## ¿Qué usamos en esta etapa?

El sistema actual usa herramientas habituales para una aplicación web local:

- Python 3.12
- Django
- PostgreSQL
- Uvicorn
- WhiteNoise
- librerías para entorno y pruebas

Estas tecnologías permiten que la app funcione en un equipo local, con usuarios, permisos y base de datos.

## ¿Por qué esto importa?

Cada herramienta tiene su propia licencia. Eso no significa que el proyecto completo tenga un problema, pero sí que antes de usarlo en producción o publicarlo es importante revisar lo que cada componente permite.

En esta primera etapa no se ha decidido aún una licencia oficial para el código propio del proyecto. Esa decisión debe hacerse con cuidado antes de publicarlo o entregarlo a terceros.

## Lo que ya está integrado

Las dependencias principales del proyecto incluyen:

- Python
- Django
- PostgreSQL
- psycopg
- WhiteNoise
- Uvicorn
- dotenv
- librerías de desarrollo como Ruff y Coverage
- ReportLab 4.4.3 para PDF local, Pillow 12.3.0 y charset-normalizer 3.5.1; pypdf 6.10.0 solo para validación de desarrollo.

Los reportes usan Platypus y tablas con encabezados repetidos según la [documentación oficial de ReportLab](https://docs.reportlab.com/reportlab/userguide/ch7_tables/). No se consultan servicios externos para generar documentos.

Estas herramientas ya están configuradas para que la aplicación pueda correr de forma local y probarse con usuarios reales, aunque no es aún un sistema completo de vigilancia.

## Qué falta por definir

La integración opcional usa Ultralytics 8.4.157, PyTorch 2.11.0, torchvision 0.26.0, OpenCV 5.0.0.93 y NumPy 2.5.2, fijados en `requirements-vision.txt`. Los pesos YOLO26s, SHA-256 y licencia AGPL-3.0/alternativa Enterprise están documentados en [VISION.md](VISION.md). No se asigna por ello licencia al código propio.

Otras piezas siguen pendientes según necesidad:

- FFmpeg
- Redis
- canales de mensajes

Estas tecnologías pueden tener condiciones de uso distintas y requieren revisar la licencia exacta antes de elegirlas y distribuir el sistema.

## Recomendación práctica

Antes de integrar modelos o uso de video inteligente, conviene:

1. comprobar la fuente oficial del modelo,
2. revisar la licencia,
3. confirmar que el artefacto es autorizado,
4. guardar los datos fuera del repositorio,
5. documentar qué versión se usa y cómo se valida.

## Regla importante

El icono local `static/img/bell.svg` procede de [Lucide](https://github.com/lucide-icons/lucide/blob/main/icons/bell.svg), bajo ISC. Su aviso se conserva en `static/img/lucide-LICENSE.txt`. No carga recursos desde CDN ni añade una dependencia de ejecución; no cambia la licencia del código propio.

No se debe descargar ni usar modelos, videos o imágenes de terceros sin permiso. Tampoco conviene publicar evidencia, cámaras reales o datos sensibles en GitHub.

La detección de vehículos en MP4 está integrada. La ocupación y RTSP permanecen pendientes.
