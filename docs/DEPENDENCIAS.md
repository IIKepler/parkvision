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

Estas herramientas ya están configuradas para que la aplicación pueda correr de forma local y probarse con usuarios reales, aunque no es aún un sistema completo de vigilancia.

## Qué falta por definir

Más adelante se agregará trabajo con visión artificial, lo que implica partes como:

- YOLO
- OpenCV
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

No se debe descargar ni usar modelos, videos o imágenes de terceros sin permiso. Tampoco conviene publicar evidencia, cámaras reales o datos sensibles en GitHub.

La parte de modelos y detección automática aún no está activa en este proyecto; se documenta como preparación para etapas futuras.
