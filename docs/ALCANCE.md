# Alcance del proyecto

## ¿Qué busca resolver ParkVision IA?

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
| 2 | Cámaras y visualización de estado | Parcial: videos MP4 y zonas rectangulares; RTSP pendiente |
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
