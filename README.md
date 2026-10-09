# ParkVision IA

ParkVision IA es un prototipo para ayudar a organizar y controlar el uso de estacionamientos privados. La idea es facilitar la administración, la seguridad y la trazabilidad sin depender de herramientas externas.

Esta versión incluye usuarios, permisos, historial, cámaras simuladas con MP4, detección YOLO, zonas rectangulares, alertas de presencia prolongada con revisión humana y reportes PDF. No hay sitio piloto: la ocupación real y las cámaras en vivo no están validadas.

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
- Tema automático según la hora del equipo: claro de 09:00 a 21:00 y oscuro el resto del día, también en el login. El botón manual conserva la elección hasta el siguiente cambio horario.
- Análisis YOLO26s en un proceso independiente, con cola, progreso y cancelación.
- Recuadros de vehículos sincronizados con la reproducción y conservados en PostgreSQL.
- Zonas rectangulares editables sobre el MP4, con revisiones y umbral de presencia.
- Alertas de prueba confirmables o descartables por administrador y guardia.
- Exportación PDF por análisis, con resultados, revisión humana y límites de validez.

## ¿Qué todavía no está implementado?

- Carga de cámaras en tiempo real.
- Detección automática de ocupación.
- Reservas y permanencias.
- Reglas operativas avanzadas y validación de precisión en un sitio piloto.
- Retención de evidencias, reportes agregados y respaldos automáticos.

La solución sigue siendo un prototipo académico y no reemplaza un sistema operativo completo de vigilancia.

## ¿Cómo se usa este proyecto?

Para iniciar web y YOLO juntos en el entorno local ya preparado, desde PowerShell en `D:\ParkVisionIA`:

```powershell
.\.venv\Scripts\python.exe manage.py runlocal
```

Mantener la terminal abierta y PostgreSQL encendido. `runserver` por sí solo no inicia el procesador de videos. Detalles en [VISION.md](docs/VISION.md).

Es un punto de partida para una aplicación que, más adelante, ayudará a:

- ver el estado de un estacionamiento,
- administrar usuarios y permisos,
- revisar accesos y acciones,
- preparar la base para análisis visual real.

## Documentación

- [Estado completo, versiones exactas y decisiones técnicas para el informe](docs/PROYECTO_Y_DECISIONES_TECNICAS.md)
- [Acceso accesible y avisos del turno](docs/AVISOS.md)
- [Entrenamiento y validación local de YOLO](docs/ENTRENAMIENTO.md)

- [Instalación y preparación](docs/INSTALACION.md)
- [Arquitectura simple del proyecto](docs/ARQUITECTURA.md)
- [Manual de operación](docs/OPERACION.md)
- [Pruebas y validación](docs/VALIDACION.md)
- [YOLO local: preparación, arranque y límites](docs/VISION.md)
- [Zonas, alertas y reportes sin sitio piloto](docs/ZONAS.md)
- [Respaldo y recuperación](docs/RECUPERACION.md)
- [Dependencias y licencias](docs/DEPENDENCIAS.md)
- [Preparación para GitHub](docs/GITHUB.md)
- [Alcance del proyecto](docs/ALCANCE.md)
- [Trazabilidad de objetivos](docs/TRAZABILIDAD.md)

## Importante

El arranque no descarga modelos: su preparación es un paso explícito. La inferencia permanece local y detecta vehículos y personas cuando el modelo incluye esas clases; no identifica personas ni patentes. Videos y pesos quedan fuera del repositorio.

No se ha asignado aún una licencia formal al código propio. Esa decisión debe tomarse con cuidado antes de compartirlo públicamente.
