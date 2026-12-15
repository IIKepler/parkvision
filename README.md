# ParkVision IA

El monitoreo en vivo puede enviar fotogramas a un servidor ONNX privado. [Instalación del detector y configuración de ParkVision](inference_service/README.md).

08-12-2026: Monitoreo admite detecciones YOLO simultáneas en las cuatro cámaras en vivo, con recuadros y conteos por tarjeta. [Uso de las cámaras en vivo](docs/MONITOREO_MOSAICO_VIVO.md).

18-11-2026: Monitoreo muestra detecciones automáticamente al activar análisis, con actualización de imagen/resultado conjunta y procesamiento sin la espera fija anterior de medio segundo. Guía y límites en [Monitoreo local](docs/MONITOREO_MOSAICO_VIVO.md).

18-11-2026: [Plazas con editor de mapa espacial](docs/MAPA_ESTACIONAMIENTO.md), independiente de conexión/análisis: crear, mover y ajustar cada vértice de las plazas en el plano; cámara y análisis en Monitoreo. Las plazas independientes conservan estado Sin observación.

16-11-2026: [Mapa del estacionamiento](docs/MAPA_ESTACIONAMIENTO.md) en Monitoreo: plano esquemático ajustable conectado a zonas vivas, estados con caducidad y configuración administrativa integrada.

16-11-2026: [Visitas operativas y privacidad](docs/VISITAS_OPERATIVAS.md): registro manual, duración elegida y contacto visible al guardia solo mientras la visita está abierta y vigente; detalle posterior para administración. Los MP4 operativos se retiraron previamente; las descripciones siguientes conservan contexto histórico.

Actualización 09-11-2026: mosaico de cuatro MP4, inicio al reproducir, Visitas aparte y métricas diferenciadas por rol. Cámara Android MJPEG local implementada con worker y zonas/permanencia independientes; teléfono real y precisión todavía pendientes de ensayo. [Guía de uso, límites y recuperación](docs/MONITOREO_MOSAICO_VIVO.md) · [Verificación del incremento](specs/012-monitoreo-mosaico/validation.md).

ParkVision IA es un prototipo para ayudar a organizar y controlar el uso de estacionamientos privados. La idea es facilitar la administración, la seguridad y la trazabilidad sin depender de herramientas externas.

Esta versión incluye usuarios, permisos, historial, cámaras simuladas con MP4, detección YOLO, zonas rectangulares/poligonales, alertas de presencia prolongada con revisión humana y reportes PDF. No hay sitio piloto: la ocupación real y las cámaras en vivo no están validadas.

Desde el 17 de octubre: monitoreo por cámara con espacios delineados, ocupación estimada desde detecciones guardadas y prueba manual diferenciada. Contadores automáticos para plazas configuradas como visitas, límite inicial de dos horas, escala de ensayo y alertas internas persistentes. [Cómo configurar y probar](docs/MONITOREO_ESTACIONAMIENTOS.md).

## ¿Qué ya está listo?

- Inicio de sesión y cierre de sesión.
- Interfaz clara/oscura con control de tema en la barra superior y menú retráctil **Perfil**: contraseña y salida; gestionar usuarios y configurar el recinto solo para administradores.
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
- Zonas rectangulares o poligonales de 3 a 20 puntos sobre el MP4, con ajuste de vértices, revisiones y umbral de presencia.
- Eliminación de zona y su historial con confirmación explícita del administrador; conserva cámara, video, detecciones, otras zonas y auditoría.
- Alertas de prueba confirmables o descartables por administrador y guardia.
- Exportación PDF por análisis, con resultados, revisión humana y límites de validez.
- Zonas de entrada, pasos de personas/vehículos con seguimiento local y visitas confirmadas por el guardia, en minutos u horas. Gestión simplificada en Monitoreo → Visitas; registro y salida en panel compacto, historial y datos técnicos plegados.
- Reloj compartido del MP4, salida manual y aviso visual de plazo excedido fuera de Monitoreo; visitas incluidas en PDF. [Uso y límites](docs/VISITAS.md).

## ¿Qué todavía no está implementado?

- Carga de cámaras en tiempo real.
- Ocupación de terreno validada; la estimación sobre MP4 sí está implementada.
- Reservas y permanencias reales en un sitio piloto; las visitas simuladas sobre MP4 sí están implementadas.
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

- [Estado actual y siguiente paso](docs/ESTADO_PROYECTO.md)
- [Especificaciones por capacidad y mejora](specs/README.md)
- [Método de trabajo SDD](docs/METODO_SDD.md)
- [Registro de decisiones](docs/DECISIONES.md)
- [Posibles mejoras no autorizadas](docs/ROADMAP.md)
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
- [Validación de la adaptación documental SDD](docs/VALIDACION_SDD.md)

## Importante

El arranque no descarga modelos: su preparación es un paso explícito. La inferencia permanece local y detecta vehículos y personas cuando el modelo incluye esas clases; no identifica personas ni patentes. Videos y pesos quedan fuera del repositorio.

No se ha asignado aún una licencia formal al código propio. Esa decisión debe tomarse con cuidado antes de compartirlo públicamente.
