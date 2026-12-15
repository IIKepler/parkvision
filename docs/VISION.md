# YOLO local para MP4

## Alcance

Actualización del 7 de octubre: los nuevos análisis incluyen también `person` cuando el modelo posee esa clase, para zonas restringidas sin identificación. Se conserva `kind` canónico junto al nombre visible para no confundir los IDs de modelos personalizados. Los análisis antiguos conservan sus resultados; no sirven para evaluar personas sin reanálisis. Entrenamiento local y activación controlada en [ENTRENAMIENTO.md](ENTRENAMIENTO.md).

YOLO26s preentrenado detecta autos, motos, buses y camiones. El administrador solicita o cancela un análisis desde Cámaras o Monitoreo; el guardia consulta resultados de fuentes habilitadas. La reproducción permanece disponible durante el análisis. Los recuadros se muestran cuando termina el trabajo.

Un proceso separado toma trabajos de PostgreSQL, decodifica con OpenCV y analiza hasta 5 muestras por segundo. Guarda tiempos reales, cajas normalizadas, confianza, versión del motor, nombre y SHA-256 del modelo, resolución y dispositivo. Incluye muestras vacías para no mantener recuadros antiguos. El navegador sincroniza los resultados con reproducción, pausa, avance y bucle.

No cuenta vehículos únicos ni identifica personas o patentes. Un fallo, una muestra ausente o cero detecciones nunca equivalen a estacionamiento libre.

## Preparación explícita

PowerShell, desde `D:\ParkVisionIA`, con el entorno existente:

```powershell
# Variante CUDA 12.8 comprobada en la GPU NVIDIA de este equipo.
.\.venv\Scripts\python.exe -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r requirements-vision.txt
.\.venv\Scripts\python.exe scripts/prepare_vision.py
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

Sin GPU NVIDIA, usar el índice oficial `https://download.pytorch.org/whl/cpu` en lugar de CUDA. El rendimiento CPU no está medido en este proyecto.

`prepare_vision.py` descarga pesos únicamente al ejecutarlo explícitamente: verifica el SHA-256 oficial, guarda en `runtime/models/` y no reemplaza archivos existentes con hash diferente. Ni web ni procesador ejecutan este script al arrancar.

## Arranque local

Si PostgreSQL portátil está detenido:

```powershell
.\.venv\Scripts\python.exe scripts/portable_postgres.py start
```

Arranque recomendado: iniciar web y YOLO juntos y mantener esta terminal abierta. Requiere `PARKVISION_LOCAL_HTTP=true` y PostgreSQL disponible:

```powershell
.\.venv\Scripts\python.exe manage.py runlocal
```

`runlocal` actualiza los archivos estáticos, arranca Uvicorn y un procesador independiente, y los detiene con Ctrl+C. Reutiliza un procesador existente sin detenerlo al salir. No descarga modelos ni inicia PostgreSQL automáticamente. Si el puerto está ocupado, cerrar el servidor anterior o usar `--port 8001`. Si un proceso iniciado por el comando termina, se detiene el otro y se muestra el error; no queda una web aparentemente operativa sin su procesador.

### Arranque separado (avanzado)

`python manage.py runserver` inicia solo la web, no YOLO. Para operar los procesos por separado, mantener el procesador en otra terminal:

```powershell
.\.venv\Scripts\python.exe manage.py analyze_videos
```

En otra terminal, iniciar el sitio. La configuración de desarrollo existente debe tener `PARKVISION_LOCAL_HTTP=true`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn config.asgi:application --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Abrir `http://127.0.0.1:8000/acceso/`, ingresar como administrador y pulsar **Analizar video**. `python manage.py analyze_videos --once` procesa un trabajo pendiente y sale. `python manage.py analyze_videos --video ID` analiza una fuente concreta desde la consola local; su auditoría no se atribuye a un usuario web.

Un bloqueo asesor de PostgreSQL impide dos procesadores por base. Al reiniciar, los trabajos interrumpidos se marcan fallidos para permitir reintento. Cancelar o retirar la fuente impide escrituras tardías. Sin procesador, los trabajos permanecen en cola y el panel informa desconexión.

### Reanálisis en espera

El mensaje de procesador detenido o sin respuesta no implica un problema de Internet ni impide reutilizar un MP4. La solicitud queda en cola y se procesa cuando YOLO vuelve. No es necesario borrar el video ni cargarlo nuevamente. El 2 de octubre se comprobó este caso con la fuente Prueba: el servidor `runserver` estaba activo pero no existía proceso `analyze_videos`; al iniciarlo, la solicitud pendiente completó sus 225 muestras.

## Configuración

- `PARKVISION_MODEL_PATH`: archivo local confiable; por defecto `runtime/models/yolo26s.pt`.
- `PARKVISION_VISION_DEVICE`: `auto`, `cpu` o índice CUDA; por defecto `auto`.
- `PARKVISION_IMAGE_SIZE`: 640, 960 o 1280; por defecto 1280.
- Confianza inicial: 0.35. Muestreo inicial: 5 por segundo.

Reiniciar web y procesador después de cambiar configuración. No cargar pesos de origen desconocido. El motor se importa solo en el procesador, con modo offline, instalación automática y sincronización de telemetría desactivadas. No se envían videos a servicios externos.

## Modelo y licencia

- Ultralytics 8.4.157; PyTorch 2.11.0; torchvision 0.26.0; OpenCV 5.0.0.93; NumPy 2.5.2.
- [Pesos oficiales YOLO26s, release v8.4.0](https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26s.pt).
- SHA-256: `646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b`.
- Ultralytics distribuye código y modelos bajo AGPL-3.0 y ofrece una alternativa Enterprise. Revisar los [términos oficiales](https://www.ultralytics.com/license) antes de uso comercial, distribución o integración cerrada. No se eligió ni cambió la licencia del código propio.
- [Documentación oficial de predicción](https://docs.ultralytics.com/modes/predict/).

## Exportación para ONNX Runtime · 10-12-2026

El detector operativo usa `runtime/models/yolo26s.pt`. La copia exportada es `runtime/models/yolo26s.onnx` (FP32, opset 17, dimensiones dinámicas). Con Ultralytics 8.4.157 se obtiene la misma rama de detección que usa ParkVision con `YOLO(ruta_pt).export(format="onnx", device="cpu", imgsz=1280, batch=1, opset=17, dynamic=True, simplify=False, nms=None)`. La salida tiene 84 canales: cuatro coordenadas y 80 puntuaciones de clase por candidato.

Para reproducir las detecciones en otro servidor, aplicar el mismo ajuste de tamaño con relleno a múltiplos de 32, RGB normalizado y formato NCHW. Elegir la clase de mayor puntuación por candidato, filtrar las cinco clases de ParkVision con confianza superior a 0,35, aplicar supresión por clase con IoU 0,70 y devolver hasta 100 cajas por imagen, escaladas a sus dimensiones originales. El lote de verificación y su comparación uno a uno están en `runtime/qa/check_onnx_parity.py`; la prueba usa imágenes públicas de COCO128.

## Límites comprobados

El MP4 local de 45 segundos se procesó con NVIDIA RTX 3050 Ti Laptop GPU: 225 muestras, entrada 1280 y resultados persistidos. Esto comprueba funcionamiento, no precisión ni tiempo real. En su vista cenital YOLO26n omitía vehículos; YOLO26s detectó más, pero todavía omite autos y puede dar falsos positivos. No se cambiaron etiquetas ni se inventaron detecciones para compensarlo.

Para ocupación faltan polígonos por espacio, datos anotados y estabilidad temporal, separando siempre el estado no observado. RTSP, retención automática y despliegue Docker del procesador permanecen pendientes.
