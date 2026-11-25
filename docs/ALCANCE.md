# Alcance del proyecto

## Ampliación autorizada 012 + 011 · 09-11-2026

Se implementa el mosaico MP4 y los paneles por rol definidos en [012](../specs/012-monitoreo-mosaico/spec.md), y una cámara MJPEG privada con plazas/permanencia en vivo según [011](../specs/011-camara-en-vivo/spec.md). Visitas vuelve a una sección propia y reproducir activa el registro MP4 compatible; sustituye únicamente esas reglas de presentación/inicio de 007/010, conservando su historia e IDs. La cámara real y precisión siguen sin validación física; prueba sintética no equivale a piloto. [Uso/límites](MONITOREO_MOSAICO_VIVO.md). No se modifican HU/RF/RNF históricos ni COBIT 2019.

## Ampliación autorizada 007 · 17-10-2026

Incluye ocupación estimada por plaza en MP4, contornos manuales editables, clasificación explícita de visitas, límite inicial de dos horas y avisos internos; prueba manual con escala acelerada diferenciada. Rediseño sobrio y legible con navegación por secciones. Sustituye cualquier descripción histórica de ocupación MP4 como no implementada; ocupación real certificada, RTSP e identidad siguen fuera del incremento. [Spec](../specs/007-monitoreo-estacionamientos/spec.md).


Desde el 10 de octubre de 2026, los requisitos detallados se organizan en [especificaciones](../specs/README.md) y se relacionan con pruebas en [TRAZABILIDAD](TRAZABILIDAD.md). La adopción documental no amplía el alcance funcional ni convierte los pendientes en trabajo autorizado. Se preservan las etapas históricas de este documento.

## ¿Qué busca resolver ParkVision IA?

Incremento autorizado el 14 de octubre de 2026: [006 entradas y visitas MP4](../specs/006-entradas-visitas-mp4/spec.md), con registro manual de visita, plazo y salida, y aviso visual usando reloj del video. No amplía el alcance a identidad, autorizaciones automáticas, RTSP ni ocupación certificada. No sustituye los objetivos históricos siguientes.

ParkVision IA nació como una idea para ayudar a organizaciones que administran estacionamientos privados. La necesidad principal es sencilla: tener mejor control del ingreso, la ocupación, la seguridad y la trazabilidad sin depender de procesos manuales.

Se planteó como una herramienta de uso local, pensada para una organización dentro de su propio recinto. No es un servicio en la nube ni un producto para uso general.

## Contexto inicial

Se considera un caso real de un condominio con varios desafíos: muchas cámaras, registros manuales, tareas simultáneas y dificultad para encontrar información cuando se necesita. Esto sirvió como referencia para definir la solución.

Es importante aclarar que este es solo un ejemplo de contexto, no una estadística general ni una validación del mercado. El proyecto sigue siendo un prototipo académico.

## Objetivos del proyecto

El proyecto busca crear una base útil para:

- gestionar usuarios y permisos,
- mantener control de accesos,
- organizar información del estacionamiento,
- preparar la base para futuras cámaras y detección automática,
- dejar un historial claro para auditoría.

## Etapas propuestas

| Etapa | Objetivo | Estado |
|---|---|---|
| 1 | Entorno, base de datos, usuarios y permisos | Realizado |
| 2 | Cámaras y visualización de estado | Parcial: videos MP4 y zonas rectangulares/poligonales; RTSP pendiente |
| 3 | Detección y ocupación | Parcial: vehículos y presencia en zonas; disponibilidad real pendiente |
| 4 | Reglas, alertas y validación | Parcial: presencia prolongada en MP4 y revisión humana; terreno pendiente |
| 5 | Historial operativo y reportes | Parcial: historial de evaluaciones y alertas, PDF por análisis |
| 6 | Respaldo, recuperación y pruebas finales | Pendiente |

## Reglas importantes para el siguiente desarrollo

La eliminación de cámaras simuladas está disponible para administradores con confirmación explícita. Elimina permanentemente el video y sus análisis, detecciones, zonas, evaluaciones y alertas; conserva la auditoría. La desactivación sigue disponible para conservar datos.

1. Una reserva administrativa no significa que el vehículo esté autorizado automáticamente.
2. Si una cámara falla, no se debe asumir que el espacio está libre.
3. La detección automática no debe identificar personas ni conductores de forma invasiva.
4. Reconocimiento facial, biometría y análisis de identidad no forman parte de este proyecto.
5. Las cámaras, modelos y videos deben usarse con autorización y criterio.

## Qué está validado y qué no

Se comprobó administración, MP4, temas, YOLO, zonas, reglas con detecciones conocidas, revisión de alertas y PDF. No existe sitio piloto. Falta medir precisión con anotaciones, ocupación real, RTSP y desempeño en terreno. Detalle en VALIDACION.md y ZONAS.md.

Esto significa que el proyecto todavía tiene una parte importante por completar antes de hablar de resultados operativos reales.

## Aclaración autorizada · 16-11-2026

RF-013-11 incorpora nombre declarado, teléfono y matrícula escritos manualmente para visitas con duración acordada. Sustituye el plazo fijo para nuevos registros manuales; no cambia históricos ni permite reconocimiento automático de matrícula/identidad. Guardia accede al contacto durante visita abierta vigente; después, solo administración. Ver VISITAS_OPERATIVAS.md.
