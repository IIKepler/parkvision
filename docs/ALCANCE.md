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
| 2 | Cámaras y visualización de estado | Parcial: videos MP4 locales y reproducción; RTSP y zonas pendientes |
| 3 | Detección y ocupación | Pendiente |
| 4 | Reglas, alertas y validación | Pendiente |
| 5 | Historial operativo y reportes | Pendiente |
| 6 | Respaldo, recuperación y pruebas finales | Pendiente |

## Reglas importantes para el siguiente desarrollo

1. Una reserva administrativa no significa que el vehículo esté autorizado automáticamente.
2. Si una cámara falla, no se debe asumir que el espacio está libre.
3. La detección automática no debe identificar personas ni conductores de forma invasiva.
4. Reconocimiento facial, biometría y análisis de identidad no forman parte de este proyecto.
5. Las cámaras, modelos y videos deben usarse con autorización y criterio.

## Qué está validado y qué no

Lo que ya se comprobó en la primera etapa es la administración del sistema: login, permisos, usuarios y auditoría. Lo que falta por probar es la parte de video, detección, ocupación real y alertas automáticas.

Esto significa que el proyecto todavía tiene una parte importante por completar antes de hablar de resultados operativos reales.
