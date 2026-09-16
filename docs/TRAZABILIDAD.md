# Trazabilidad del proyecto

## ¿Qué se está siguiendo?

La forma de trabajo del proyecto está ordenada por objetivos grandes y por etapas. Esto ayuda a mantener claro qué ya está funcionando, qué falta y cómo encaja cada parte.

## Objetivos principales

- Gestionar acceso y roles.
- Mantener un registro ordenado de las acciones.
- Preparar la base para cámaras y detección.
- Crear historial útil para administración y revisión.
- Dejar la solución preparada para etapas futuras.

## Estado actual

### Ya hecho

- entorno local,
- PostgreSQL,
- usuarios y permisos,
- administración básica,
- auditoría de acciones,
- paneles para administrador y guardia.
- cámaras simuladas mediante videos MP4 persistidos localmente;
- permisos de administración y auditoría de altas, cambios y retiros de videos;
- reproducción de varias fuentes locales, pausa, avance y bucle;
- tema claro/oscuro persistente y disponible en el acceso.

### Pendiente

- cámaras conectadas,
- captura RTSP, análisis de video y ocupación,
- alertas automáticas,
- validación humana,
- reportes más completos,
- respaldos y recuperación automatizados.

## Cómo se organiza el desarrollo

### Incremento 02 parcial: videos locales y tema

| Solicitud | Implementación | Verificación |
|---|---|---|
| Agregar varios MP4 como cámaras simuladas | `VideoSource`, migración 0003, formularios y rutas `/camaras/` | `operations/tests/test_video.py` |
| Monitorear videos locales | `/monitoreo/`, entrega autenticada por rangos, reproducción en navegador | Pruebas HTTP y `scripts/check_video_ui.py` |
| Modo oscuro funcional | Variables de color, tema antes del primer render y preferencia local | `scripts/check_video_ui.py` |

La reproducción no genera detecciones, disponibilidad ni ocupación. Los archivos permanecen fuera de Git.

La idea es avanzar por incrementos, para no mezclar funcionalidades complejas con la parte base del sistema. Esto reduce riesgo y permite comprobar cada paso antes de seguir.

## Importante

El proyecto sigue siendo un prototipo académico y no una solución lista para uso crítico sin más validación. La trazabilidad muestra el progreso real, no promesas futuras.
