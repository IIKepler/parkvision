# Arquitectura local de ParkVision IA

Diagrama de componentes inspirado en la referencia visual del usuario: bloques técnicos, marcas Django/PostgreSQL, grupos y flechas rotuladas. No copia tecnologías de la fotografía que el proyecto no utiliza.

## Evidencia y alcance

Inspección estática del 2 de noviembre de 2026. Proyecto original: `D:/ParkVisionIA`, HEAD `089a4d69d13273495a411ba6b5cbaabb0e387aed`, origen `https://github.com/IIKepler/parkvision.git`, con cambios pendientes conservados. Se representa el árbol de trabajo actual, no únicamente ese HEAD. No se ejecutaron servicios, análisis, migraciones ni pruebas funcionales de la aplicación para generar este documento.

Archify verifica sus referencias contra un commit. Por eso se copiaron 27 archivos seleccionados de código/configuración/documentación, sin `.env`, videos, modelos, bases ni credenciales, a `runtime/archify-evidence/architecture-parkvision-20261102-181806`. Esa copia auxiliar tiene una instantánea local `79cf35865aa3112dce5c84153de00cc0754264ff`. No se creó ningún commit ni se cambió el índice en el repositorio del proyecto. Los enlaces de evidencia usan `local-only`: la instantánea no está publicada en GitHub.

## Lectura

- Navegador: interfaz de guardia/administrador y consultas de avisos.
- Django/Uvicorn: proceso web con autenticación, permisos, CSRF, lógica de plazas/visitas y WhiteNoise. Las pantallas y los servicios internos se agrupan, no se presentan como microservicios.
- PostgreSQL: metadatos, usuarios, auditoría, trabajos en cola, detecciones, zonas, sesiones y alertas. Los MP4 y pesos no se guardan como blobs en esta base.
- Procesador YOLO: proceso separado, bloqueo exclusivo en PostgreSQL, OpenCV, pesos locales, PyTorch y ByteTrack. También evalúa zonas y guarda resultados.
- MP4 y pesos: archivos privados locales, leídos por sus propietarios reales. La web entrega video por rangos tras verificar acceso.
- PDF: documento generado en memoria por ReportLab en el proceso web y entregado como descarga, no un servidor adicional.

Las flechas representan solicitudes u operaciones iniciadas por su origen, no solamente el sentido de los bytes. «Cola y resultados» resume lectura/escritura del worker en PostgreSQL; no implica Redis, Celery ni un broker independiente. `runlocal` sirve HTTP solo en loopback; no se afirma despliegue seguro en red. Entrenamiento/validación son herramientas CLI opcionales fuera del recorrido de ejecución dibujado. La cámara en vivo sigue en propuesta 011.

## Archivos

- `candidate.json`: especificación editable y referencias a fuentes.
- `parkvision-arquitectura.html`: visor autónomo, sin servidor de desarrollo.
- `parkvision-arquitectura.finalize-summary.json`: validación de especificación, artefacto y navegador.
- `visual-check/`: capturas y comprobación visual completadas en claro y oscuro.
- `parkvision-arquitectura.png`: imagen exportada para el informe.
- `parkvision-arquitectura.svg`: versión vectorial para ampliar sin perder nitidez.

## Validación de la entrega

Archify 3.0.1: validación, entrega, comprobación estricta y comprobación de navegador aprobadas. Calidad showcase: 9/9, sin errores ni advertencias. Revisión en Chrome y capturas en claro/oscuro aprobadas; inspección visual por el asistente de las capturas y del PNG final: aprobada, sin rondas de corrección geométrica. Exportaciones PNG y SVG realizadas mediante los controles del visor, sin errores JavaScript registrados.

- Recibo de entrega: `d0799da5-221f-4aab-a7d4-7b6249e3ca35`.
- SHA256 de la especificación: `68f20be6e633fa604add21c369aa922a574ed3a5800ff712a5118d9aa4236589`.
- SHA256 del HTML: `7979b9a90d64ffaf4d00a991b67daf9124f8ade2454ddbe4e48ddd00937c01bd`.
- HEAD original verificado al finalizar: `089a4d69d13273495a411ba6b5cbaabb0e387aed`, sin cambios.

Los archivos añadidos por esta tarea están en esta carpeta y en la copia auxiliar de evidencia indicada arriba. No se modificó el código de la aplicación ni se ejecutaron sus pruebas funcionales: esta verificación corresponde únicamente al diagrama.

Los controles de exportación del visor permiten obtener PNG/SVG y otros formatos sin publicar el contenido. Los resultados del diagrama no certifican el funcionamiento o precisión de la aplicación.
