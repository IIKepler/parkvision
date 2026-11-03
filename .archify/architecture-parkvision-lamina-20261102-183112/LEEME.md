# ParkVision — lámina técnica

Presentación con símbolos grandes, logos, flechas y agrupaciones inspirada en la fotografía proporcionada. Conserva los siete componentes y las ocho relaciones de la versión Archify anterior. No representa Nginx, redes VPN ni otros servicios que solo aparecen en la fotografía de referencia.

La composición SVG se dibujó específicamente para esta presentación; no se modificó el motor de Archify ni se atribuye a esta lámina el comprobante de validación del HTML anterior. Los logos Django, PostgreSQL y PyTorch se reutilizan desde su exportación vectorial, con la procedencia de marcas conservada en la versión anterior. Los demás símbolos son vectores definidos en `build.py`, sin emojis ni recursos remotos.

La fuente semántica y la evidencia de código permanecen en `../architecture-parkvision-iconos-20261102-182711/candidate.json` y en su copia de fuentes fijada anteriormente. No se volvió a certificar el funcionamiento de la aplicación ni se modificó su código.

## Archivos

- `parkvision-arquitectura.html`: visor con ampliación, ajuste, detalles por clic/teclado, descarga e impresión.
- `parkvision-arquitectura.svg`: lámina vectorial para edición e impresión.
- `parkvision-arquitectura.png`: imagen de la lámina sin controles del visor.
- `verificacion.json`: comprobaciones ejecutadas y hashes de los artefactos.
- `build.py` y `check.py`: generación y comprobación reproducibles desde la raíz del proyecto con su entorno virtual.

Verificación actual: mismos identificadores de componentes y extremos de conexiones que la fuente, detalles por teclado/clic, ampliación y ajuste, contención de página en escritorio y móvil y exportación PNG. Sin errores JavaScript. Inspección visual del asistente sobre la captura final: aprobada. En móvil la lámina conserva su tamaño legible y permite desplazamiento horizontal dentro de la vista. Diseño de impresión claro; no incluye modo oscuro.

Las flechas indican qué componente inicia cada operación, no exclusivamente el sentido de los datos. El PDF es un documento producido por el proceso web. La cámara en vivo sigue siendo una propuesta, y la arquitectura ilustrada utiliza MP4 locales.
