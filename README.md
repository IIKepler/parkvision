# ParkVision IA

ParkVision IA es un prototipo para ayudar a organizar y controlar el uso de estacionamientos privados. La idea es facilitar la administración, la seguridad y la trazabilidad sin depender de herramientas externas.

Este proyecto se enfoca en un primer paso muy importante: preparar la base de la solución. En esta versión ya existe acceso con usuarios, permisos, historial y administración básica. Lo que sigue, como cámaras, detección automática y alertas, todavía está en desarrollo.

## ¿Qué ya está listo?

- Inicio de sesión y cierre de sesión.
- Roles para administrador y guardia.
- Creación, edición y desactivación de usuarios.
- Cambios de contraseña y control de acceso por permisos.
- Configuración básica de la organización y la zona horaria.
- Historial de acciones y acceso con filtros.
- Registro de auditoría para mantener un control ordenado.
- Preparación para ejecutar el sistema localmente con PostgreSQL.
- Biblioteca de videos MP4 como cámaras simuladas: carga, edición, desactivación y retiro por administrador.
- Monitoreo de varios videos con reproducción en bucle, pausa y avance; disponible para guardias.
- Modo claro y oscuro persistente, también en el login.

## ¿Qué todavía no está implementado?

- Carga de cámaras en tiempo real.
- Detección automática de ocupación.
- Reservas y permanencias.
- Reglas de alertas y validación humana.
- Evidencias, reportes y respaldos automáticos.

La solución sigue siendo un prototipo académico y no reemplaza un sistema operativo completo de vigilancia.

## ¿Cómo se usa este proyecto?

Es un punto de partida para una aplicación que, más adelante, ayudará a:

- ver el estado de un estacionamiento,
- administrar usuarios y permisos,
- revisar accesos y acciones,
- preparar la base para análisis visual real.

## Documentación

- [Instalación y preparación](docs/INSTALACION.md)
- [Arquitectura simple del proyecto](docs/ARQUITECTURA.md)
- [Manual de operación](docs/OPERACION.md)
- [Pruebas y validación](docs/VALIDACION.md)
- [Respaldo y recuperación](docs/RECUPERACION.md)
- [Dependencias y licencias](docs/DEPENDENCIAS.md)
- [Preparación para GitHub](docs/GITHUB.md)
- [Alcance del proyecto](docs/ALCANCE.md)
- [Trazabilidad de objetivos](docs/TRAZABILIDAD.md)

## Importante

Este proyecto no descarga modelos ni reconoce personas automáticamente. La intención es mantener un enfoque seguro, local y claro, sin poner datos sensibles ni imágenes reales en repositorios públicos.

No se ha asignado aún una licencia formal al código propio. Esa decisión debe tomarse con cuidado antes de compartirlo públicamente.
