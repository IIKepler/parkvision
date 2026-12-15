# Servidor ONNX de ParkVision

Este paquete sirve el YOLO26s exportado para las cámaras en vivo. El servidor recibe un JPEG por turno y devuelve las detecciones del mismo fotograma. ParkVision mantiene la captura de video, las plazas, la caducidad y PostgreSQL. El navegador se comunica con ParkVision. El equipo que captura las imágenes necesita una ruta a los celulares.

## Instalación en un servidor Linux con Docker Compose

1. Descomprime el paquete en una carpeta privada. Deben quedar juntos `compose.yaml`, `Dockerfile`, los módulos Python y `yolo26s.onnx`. Si usas el repositorio, la carpeta es `inference_service` y debes copiar allí el modelo desde `runtime/models/` o indicar su ruta absoluta con `PARKVISION_ONNX_MODEL_FILE` en el archivo `.env` del servidor.
2. Dentro de esa carpeta genera una clave una sola vez. El comando crea `.env` con acceso limitado al propietario y conserva cualquier archivo existente al rechazar su sobrescritura.

   ```sh
   python3 -c "import os,secrets; os.umask(0o077); f=open('.env','x'); f.write('PARKVISION_ONNX_TOKEN='+secrets.token_urlsafe(32)+'\n'); f.close()"
   ```

3. Inicia el servicio y comprueba que el modelo está listo.

   ```sh
   docker compose up -d --build
   curl --fail http://127.0.0.1:8091/health
   ```

   La respuesta incluye `ready: true` y `CPUExecutionProvider`. Compose inicia el contenedor con Docker al reiniciar el servidor si se dejó activo. La imagen suministrada usa CPU. Verifica la cadencia real de cuatro cámaras en el servidor elegido antes de la presentación.
4. Para un servidor distinto al de ParkVision, publica el puerto local mediante un proxy HTTPS con certificado de confianza. Como alternativa de ensayo, desde el equipo de ParkVision abre un túnel SSH con `ssh -NT -L 127.0.0.1:8091:127.0.0.1:8091 usuario@servidor`. El túnel debe permanecer activo mientras se usa esa conexión. La dirección pública de la web y la dirección privada del detector cumplen funciones distintas.

## Configurar el equipo de ParkVision

En el `.env` de ParkVision configura los tres valores siguientes. Copia el secreto del servidor por un canal privado.

```dotenv
PARKVISION_LIVE_INFERENCE=remote
PARKVISION_ONNX_URL=https://detector.example.org
PARKVISION_ONNX_TOKEN=<mismo valor que en el servidor>
```

Sustituye el dominio de ejemplo por tu origen HTTPS. Con el túnel anterior, usa `http://127.0.0.1:8091`. El cliente verifica el certificado HTTPS. Reinicia el procesador de cámaras para aplicar el entorno. Si utilizas `runlocal`, cierra primero el procesador anterior, ya que el comando reutiliza los procesos activos. Para volver a la inferencia local, configura `PARKVISION_LIVE_INFERENCE=local` y reinicia el procesador con los pesos PyTorch disponibles.

Al conectar una cámara, comprueba que su tarjeta muestra video. Activa el análisis de la principal y conecta las adicionales. Si el servicio ONNX pierde la conexión, el video puede seguir mientras haya señal de cámara. Las observaciones dejan de ser válidas al caducar y el procesador reintenta con fotogramas nuevos.

## Contrato y modelo

`POST /detect` acepta JPEG de hasta 2 MiB con autenticación Bearer, `Content-Type: image/jpeg`, `X-Frame-Id` entero y `X-Image-Size` de 640, 960 o 1280. La respuesta incluye `sequence` y `boxes` con clase, confianza y coordenadas normalizadas respecto al JPEG original. Un servicio ocupado responde 503. Las imágenes se procesan en memoria. Una instancia carga una sesión ONNX y el arranque verifica el SHA-256 del modelo. Para sustituir los pesos se debe validar de nuevo el formato, las clases y el resultado antes de actualizar el hash en `detector.py`.

El archivo `yolo26s.onnx.manifest.json` del paquete identifica los pesos originales, el hash y la licencia de Ultralytics. Para pruebas nativas con Python 3.12, instala `requirements.txt` en un entorno independiente. Con el código en una carpeta llamada `inference_service`, fija las variables `PARKVISION_ONNX_MODEL` (ruta absoluta) y `PARKVISION_ONNX_TOKEN` en el entorno del proceso. Desde la carpeta superior ejecuta `python -m uvicorn inference_service.api:app --host 127.0.0.1 --port 8091 --workers 1 --no-access-log`.
