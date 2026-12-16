# Publicar ParkVision en EC2

En el equipo de desarrollo, revisa `git status`, añade los archivos elegidos con `git add`, revisa `git diff --cached`, crea el commit y ejecuta `git push origin main`. GitHub solo recibe commits. No subas claves, datos, videos, pesos ni archivos .env.

La instancia de ensayo usa una clave de lectura exclusiva de IIKepler/parkvision. Quien pueda cambiar main puede ejecutar código en producción. Limita ese permiso a responsables de confianza. El temporizador consulta main unos 90 segundos después del arranque y unos tres minutos después de cada ejecución. Si EC2 está apagado, en el siguiente arranque recoge la última versión. Una publicación puede interrumpir brevemente el sitio y las cámaras.

El servicio extrae las rutas indicadas en update.sh, compila imágenes y ejecuta las comprobaciones de Django. Si hay migraciones pendientes, revisa el esquema y prepara una copia antes de aplicarlas manualmente. Para un fallo de salud durante la sustitución se intenta restaurar las imágenes anteriores. Esto no recupera datos ni revierte escrituras de aplicación. El código desplegado está dentro de las imágenes. El directorio app del servidor conserva la configuración inicial. No ejecutes un build desde ese directorio.

PostgreSQL y sus volúmenes, las credenciales, los certificados y el modelo ONNX permanecen en el servidor. Cambios en infraestructura, Compose, el actualizador, pesos y la pasarela deploy/vercel requieren una actualización separada.

## IP automática al iniciar el laboratorio

Enciende la instancia ParkVision-IA y espera a que responda [el acceso](https://parkvisionia.vercel.app/acceso/). La instancia necesita IPv4 pública y la regla HTTPS existente. El temporizador parkvision-origin.timer consulta IMDSv2 unos 25 segundos después del arranque y cada minuto. Envía un aviso firmado al arrancar, al cambiar la IP o para reconfirmarla cada seis horas. Si el sitio aún no está listo, vuelve a intentarlo al minuto siguiente.

La pasarela comprueba la firma Ed25519, la hora y el acceso por TLS mutuo antes de guardar la IP en ec2-origin.json de Vercel Blob privado. Cada proceso conserva la dirección hasta 60 segundos y descarta la caché ante errores de conexión. ORIGIN_IP sirve de respaldo inicial y podría estar desactualizada. Una sesión de laboratorio vencida o una instancia detenida dejan el sitio fuera de servicio.

Para diagnosticar, consulta `systemctl list-timers parkvision-origin.timer` y `sudo journalctl -u parkvision-origin.service -n 20`. Los archivos de servicio y temporizador se instalan en /etc/systemd/system y register-origin.sh en ~/parkvision/delivery. La clave privada origin-sign.pem se genera en ese directorio con permisos 0600. Si se reemplaza la instancia, registra la nueva clave pública DER en base64 en ORIGIN_PUBLIC_KEY, configura los certificados del origen y vuelve a desplegar la pasarela. El almacén de producción aporta BLOB_READ_WRITE_TOKEN solo a Vercel. Ejecuta `node --test deploy/ec2/origin.test.mjs` tras instalar las dependencias de deploy/vercel.

## Diagnóstico en EC2

- Estado y registros con `systemctl status parkvision-update.timer` y `sudo journalctl -u parkvision-update.service -n 50`.
- Último commit aceptado en `~/parkvision/delivery/deployed`. Un cambio solo de documentación avanza este registro sin reiniciar contenedores.
- Para pausar, usa `sudo systemctl disable --now parkvision-update.timer` y espera a que termine cualquier actualización en curso.
- Si existe `~/parkvision/delivery/failed`, revisa el registro. Publica una corrección o, tras resolver la causa, renombra el archivo y ejecuta `sudo systemctl start parkvision-update.service`. Reactiva el temporizador con `sudo systemctl enable --now parkvision-update.timer`.
- Al retirar la instancia, revoca la clave ParkVision EC2 read only en GitHub.

## Inferencia en el navegador

El [procedimiento de activación y retorno](../../docs/YOLO_NAVEGADOR.md) requiere actualizar este script en EC2 e instalar compose.browser.yaml tras publicar la imagen que incluye ONNX Runtime Web. Sin ese archivo permanece el modo anterior.
