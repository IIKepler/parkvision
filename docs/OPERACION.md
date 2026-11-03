# Manual de uso

Zonas sobre MP4, revisión de alertas y exportación PDF se describen en [ZONAS.md](ZONAS.md). No requieren sitio piloto para probar el flujo; sus resultados no acreditan ocupación ni precisión en terreno.

Para designar entradas, registrar visitas en minutos/horas y recibir avisos según el reloj del MP4, consultar [VISITAS.md](VISITAS.md). Ingreso y salida son confirmaciones manuales; el reloj de simulación es distinto de la reproducción libre.

## Para empezar

Cuando el sistema está listo, el administrador crea el primer usuario principal. Desde ese momento, la aplicación permite manejar la parte operativa del estacionamiento.

## Usuario administrador

Abrir **Perfil**, en la barra superior. **Gestionar** abre usuarios y permisos; **Configurar** abre los datos del recinto. El menú también reúne cambio de contraseña y **Cerrar sesión**. Se cierra con la X, Escape o clic fuera, sin desplazar el contenido. Guardia conserva las acciones de su cuenta, no las administrativas. La navegación operativa sigue en el lateral; en móvil se abre con el botón de menú.

El administrador puede:

- crear cuentas,
- asignar roles,
- activar o desactivar usuarios,
- cambiar contraseñas,
- revisar historial,
- configurar la organización y la zona horaria.

### Recomendaciones

- No compartas credenciales por chat o correo no seguro.
- Usa contraseñas fuertes.
- Si un usuario ya no tiene que acceder, desactívalo en lugar de borrarlo.
- Revisa el historial cuando se necesite saber quién hizo algo.

## Usuario guardia

El guardia puede iniciar sesión y consultar la información correspondiente a su función. En esta etapa, la parte de detección automática y cámaras aún no está activa, por lo que el sistema lo deja claro.

El guardia puede:

- ver su actividad,
- consultar registros relevantes,
- cambiar su propia contraseña,
- cerrar sesión al terminar la jornada.

## Videos como cámaras simuladas

1. Como administrador, abrir **Cámaras > Agregar video**.
2. Completar nombre, ubicación opcional y archivo `.mp4` de hasta 1 GB.
3. Guardar y abrir **Monitoreo**. Se admiten varias fuentes, con seis reproductores por página.
4. Los controles permiten pausar, avanzar y cambiar el volumen; **Repetir** controla el bucle.
5. **Editar** permite cambiar nombre, ubicación y visibilidad. **Retirar** pide confirmación antes de retirar la copia almacenada por ParkVision, sin tocar el archivo original.

Los guardias pueden consultar y reproducir fuentes visibles; las modificaciones requieren administrador. Las altas, cambios y retiros quedan en Historial. Los videos están en `runtime/evidence/videos/`, fuera de Git y sin una ruta pública `/media/`.

La reproducción depende del códec del archivo y el navegador. MP4 con H.264 es la opción de prueba; un archivo no compatible o ausente muestra **No disponible**, nunca un estacionamiento libre. El administrador puede solicitar y cancelar análisis YOLO; al terminar aparecen recuadros sincronizados que se pueden mostrar u ocultar. Requiere el procesador descrito en [VISION.md](VISION.md). No calcula ocupación.

El tema cambia automáticamente según la hora del equipo: claro de 09:00 a 21:00, oscuro el resto. En la barra superior, junto al nombre del recinto, el botón de sol/luna permite cambiarlo hasta el siguiente límite horario sin abrir **Perfil**; la elección se conserva al navegar y también se aplica al login, donde el botón está visible sin iniciar sesión.

## Mensajes comunes

### Error de usuario o contraseña

Significa que los datos no coinciden. El sistema no revela si la cuenta existe o no.

### Demasiados intentos

Si alguien falla varias veces seguidas, la cuenta queda bloqueada temporalmente por seguridad.

### Acceso restringido

La acción no está permitida para ese rol. Esto hace que la aplicación sea más segura.

### Servicio no disponible

Si falla la base de datos o el sistema, la app no debe interpretarse como un espacio libre o disponible.

## Importante

En esta versión no hay cámaras operativas ni alertas automáticas reales. Lo que existe es la base de administración y control del sistema, listos para la siguiente fase del proyecto.
