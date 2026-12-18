# YOLO en el navegador

## Qué cambia

En el modo `browser`, una pestaña visible y autenticada de ParkVision ejecuta YOLO26s en un Web Worker. Intenta WebGPU y dispone de WebAssembly en la CPU del mismo dispositivo. El supervisor Python sigue recibiendo las señales MJPEG. Django conserva autenticación, caducidad, plazas, alertas, visitas, base de datos y distribución de resultados. El procesamiento histórico de MP4 queda fuera de este modo.

El servidor entrega una imagen pendiente por turno y alterna las cámaras en análisis. Mantiene la imagen original y compara el identificador devuelto antes de aplicar las cajas. Descarta lecturas antiguas y de cámaras desconectadas o reconfiguradas. Solo se entregan recursos y turnos a sesiones autenticadas. Se usa una concesión de cinco segundos para arbitrar entre pestañas. Una pestaña oculta o cerrada cede su turno. Otra visible puede asumirlo tras la liberación o el vencimiento.

Las observaciones caducan a los tres segundos. Sin navegador activo, sin red o ante inferencia lenta, las plazas quedan sin observación, nunca libres por ese motivo. Los plazos y alertas que necesitan continuidad pueden presentar intervalos sin datos. Para operar durante todo el turno se necesita una estación con sesión iniciada, una pestaña visible, alimentación y suspensión desactivada durante el turno.

## Preparación local

1. Instalar el entorno base siguiendo el [README](../README.md). Para uso exclusivo del navegador bastan las dependencias operativas de `requirements.txt` y un modelo previamente exportado. Usar Node.js con npm para instalar el runtime web.
2. Colocar el [YOLO26s ONNX dinámico validado](VISION.md) en `runtime/models/yolo26s.onnx`. El modelo no se incluye en Git. El navegador verifica el SHA-256 del ONNX y del binario WASM.
3. En la raíz ejecutar `npm ci --prefix operations/browser-ort --ignore-scripts --no-audit --no-fund`. Esto instala ONNX Runtime Web 1.23.2 desde el archivo de bloqueo. Conservar los avisos de licencia de Microsoft y los componentes de terceros al distribuirlos.
4. Establecer `PARKVISION_LIVE_INFERENCE=browser` en el archivo privado `.env`. Reiniciar los procesos anteriores para evitar reutilizar un supervisor en modo local o remoto.
5. Con PostgreSQL iniciado, ejecutar `.\.venv\Scripts\python.exe manage.py runlocal` y abrir [ParkVision local](http://127.0.0.1:8000/acceso/). El acceso desde otros equipos necesita HTTPS de confianza para las API de navegador.
6. En **Monitoreo** conectar la cámara y activar el análisis. Esperar el mensaje **Análisis en este navegador**. En **Inicio** comprobar el indicador del administrador. Un cambio de página puede reinicializar el motor. Una segunda pestaña visible puede indicar **Otra pestaña procesa las cámaras**.

El modo `local` usa el detector Python del equipo. El modo `remote` requiere la [API privada](../inference_service/README.md). Cambiar el modo exige reiniciar web y supervisor. El navegador no activa esos modos de respaldo por sí solo.

## Preparación de AWS para la siguiente sesión

Esta configuración es opcional y requiere una intervención en EC2. El actualizador anterior no copia scripts de despliegue ni archivos Compose. La publicación del código por sí sola conserva el modo anterior.

1. Publicar la versión probada. Verificar el commit desplegado y que la imagen incluya los módulos web. El Dockerfile obtiene el runtime con npm durante la compilación. El archivo ONNX se monta aparte.
2. En la instancia, guardar una copia de `~/parkvision/delivery/update.sh` y evitar actualizaciones concurrentes. Comprobar el SHA-256 del modelo y el permiso de lectura del usuario 10001 antes de activar el cambio. Se espera `~/parkvision/inference_service/yolo26s.onnx`. Si el modelo está en otra ubicación, configurar la ruta absoluta `PARKVISION_ONNX_MODEL_FILE` para Compose en `~/parkvision/app/.env`.
3. Copiar [el actualizador](../deploy/ec2/update.sh) a `~/parkvision/delivery/update.sh` y [el complemento de Compose](../deploy/compose.browser.yaml) a `~/parkvision/app/compose.browser.yaml`. El actualizador detecta este archivo y omite el servicio de inferencia anterior. Desde `~/parkvision/app` validar y aplicar lo siguiente solo después de verificar la imagen actualizada.

```sh
sudo docker compose -f compose.ec2.yaml -f compose.vercel.yaml -f compose.browser.yaml config --quiet
sudo docker compose -f compose.ec2.yaml -f compose.vercel.yaml -f compose.browser.yaml up -d --no-build --no-deps --wait web vercel-web live
```

4. En una sesión autorizada de Vercel comprobar la carga del modelo, que el contador se actualice, la pérdida de observación al cerrar las pestañas y la recuperación. Una vez validado, detener el antiguo detector desde `~/parkvision/inference_service` con `sudo docker compose stop detector` y verificar tras el siguiente arranque que sigue detenido. No borrar pesos, certificados, volúmenes ni la base.
5. Para volver al modo anterior, iniciar primero el detector privado, retirar el complemento de la ruta que lee el actualizador y volver a aplicar los dos archivos originales de Compose sin el tercero. Comprobar la salud de la API y una detección.

## Costos y límites

- El navegador descarga aproximadamente 38,1 MB de pesos y 25,5 MB de WebAssembly por perfil y origen en la primera carga. Los archivos se sirven desde el propio sitio en fragmentos de hasta 3 MiB. La caché local puede evitar descargas sucesivas. Los usuarios con acceso pueden conservar una copia. No usar equipos públicos para datos sensibles.
- La cámara permanece conectada al servidor. El envío de imágenes para inferencia añade tráfico incluso cuando la pestaña que procesa está en Inicio. Estos intercambios son adicionales a la visualización del mosaico. Medir GB de salida, invocaciones de Vercel y latencia antes de presupuestar ahorro. El costo horario de una instancia encendida del mismo tamaño no baja automáticamente.
- La confianza en los resultados depende del dispositivo y del operador. La validación de formato, turnos y antigüedad no demuestra que un navegador modificado haya ejecutado el modelo honestamente. Usar estaciones y cuentas de confianza. Evitar decisiones automáticas de seguridad o cobro basadas solo en estas detecciones.
- Revisar la [licencia de Ultralytics](https://www.ultralytics.com/license) antes de distribuir los pesos comercialmente. La exportación no cambia esa licencia. Consultar [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/deploy.html) y [su licencia](https://github.com/microsoft/onnxruntime/blob/main/LICENSE).

## Reutilización en el mosaico

En Monitoreo el motor conserva hasta 12 imágenes o 16 MiB en la memoria de la pestaña. El supervisor sigue validando los turnos y el servidor solo sustituye el JPEG analizado por su referencia SHA-256 si coincide con uno enviado a la pestaña que tiene la concesión vigente. La identidad de la imagen no sustituye la revisión, secuencia, vigencia ni las detecciones del turno. Se conservan las cajas y el plazo de tres segundos.

Una imagen ausente provoca la reapertura de ese flujo con JPEG completos. Se dejan de pedir referencias durante 12 segundos. Otros espectadores siguen recibiendo imágenes completas. El ahorro depende de cuántos resultados se muestran en la pestaña que procesa. Inicio sin mosaico, vistas previas, descargas del modelo y espectadores adicionales siguen generando tráfico. Para medir el ahorro total se deben contar juntos el motor y el mosaico.

El mosaico muestra la captura vigente más reciente mientras YOLO trabaja. El conteo se actualiza con la última observación y caduca por separado. Las cajas se limitan a la imagen exacta que las originó. Por eso pueden verse con menos frecuencia que los conteos cuando el video va más rápido que el modelo.

El supervisor conserva como máximo un fotograma pendiente por cámara para analizar. La cadencia de captura determina parte del tráfico. Mostrar más imágenes por segundo puede aumentar la transferencia aunque la resolución y el ritmo de inferencia se mantengan.

## Verificación reproducible

La prueba de navegador requiere Edge, Playwright, PostgreSQL temporal, las dependencias del proyecto y la imagen de ejemplo `bus.jpg` instalada con Ultralytics en el entorno virtual de Windows. Desde la raíz se ejecuta con `.\.venv\Scripts\python.exe manage.py test scripts.check_browser_inference operations.tests.test_browser_inference`. Se inyecta el mismo JPEG en tres canales y se observa la respuesta del panel. No equivale a medir el desempeño de tres teléfonos físicos ni la precisión sobre una maqueta.
