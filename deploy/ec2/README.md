# Publicar ParkVision en EC2

En el equipo de desarrollo, revisa `git status`, añade los archivos elegidos con `git add`, revisa `git diff --cached`, crea el commit y ejecuta `git push origin main`. GitHub solo recibe commits. No subas claves, datos, videos, pesos ni archivos .env.

La instancia de ensayo usa una clave de lectura exclusiva de IIKepler/parkvision. Quien pueda cambiar main puede ejecutar código en producción. Limita ese permiso a responsables de confianza. El temporizador consulta main unos 90 segundos después del arranque y unos tres minutos después de cada ejecución. Si EC2 está apagado, en el siguiente arranque recoge la última versión. Una publicación puede interrumpir brevemente el sitio y las cámaras.

El servicio extrae las rutas indicadas en update.sh, compila imágenes y ejecuta las comprobaciones de Django. Si hay migraciones pendientes, revisa el esquema y prepara una copia antes de aplicarlas manualmente. Para un fallo de salud durante la sustitución se intenta restaurar las imágenes anteriores. Esto no recupera datos ni revierte escrituras de aplicación. El código desplegado está dentro de las imágenes. El directorio app del servidor conserva la configuración inicial. No ejecutes un build desde ese directorio.

PostgreSQL y sus volúmenes, las credenciales, los certificados y el modelo ONNX permanecen en el servidor. Cambios en infraestructura, Compose, el actualizador, pesos y la pasarela deploy/vercel requieren una actualización separada. Si cambia la IP pública de EC2, actualiza ORIGIN_IP en Vercel y vuelve a desplegar la pasarela.

## Diagnóstico en EC2

- Estado y registros con `systemctl status parkvision-update.timer` y `sudo journalctl -u parkvision-update.service -n 50`.
- Último commit aceptado en `~/parkvision/delivery/deployed`. Un cambio solo de documentación avanza este registro sin reiniciar contenedores.
- Para pausar, usa `sudo systemctl disable --now parkvision-update.timer` y espera a que termine cualquier actualización en curso.
- Si existe `~/parkvision/delivery/failed`, revisa el registro. Publica una corrección o, tras resolver la causa, renombra el archivo y ejecuta `sudo systemctl start parkvision-update.service`. Reactiva el temporizador con `sudo systemctl enable --now parkvision-update.timer`.
- Al retirar la instancia, revoca la clave ParkVision EC2 read only en GitHub.
