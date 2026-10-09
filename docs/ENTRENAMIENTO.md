# Entrenamiento y validacion local

Este flujo no cambia el modelo operativo ni envia imagenes a la nube. Requiere las dependencias de `requirements-vision.txt` ya preparadas. No se entreno un modelo nuevo: aun faltan datos etiquetados representativos. Mantener videos, etiquetas y resultados dentro de `runtime/`, fuera de Git.

## Preparar ejemplos

1. Reunir MP4 propios/autorizados, de dia y noche, con oclusiones y perspectivas variadas. Sin sitio piloto, los resultados siguen siendo experimentales.
2. Extraer fotogramas espaciados con un editor local; evitar cientos de fotogramas casi iguales. Registrar el video y horario de origen en un inventario privado.
3. Anotar manualmente cajas con una herramienta local que exporte YOLO. Una prediccion automatica es una preetiqueta, no verdad de referencia. Revisar tambien falsos positivos y objetos omitidos.
4. Separar videos completos por origen/sesion entre entrenamiento, validacion y prueba. No repartir fotogramas contiguos del mismo video entre particiones. El comprobador detecta copias identicas, no escenas casi iguales.
5. Conservar negativos revisados con un `.txt` vacio; una etiqueta ausente se considera un error, no un negativo.

Estructura dentro de `runtime/datasets/estacionamiento-v1/`: `images/train`, `images/val`, `images/test`, `labels/train`, `labels/val`, `labels/test`. Imagenes JPG/PNG y etiquetas con el mismo nombre. Un archivo YAML `dataset.yaml` en esa carpeta:

```yaml
path: .
train: images/train
val: images/val
test: images/test
names:
  0: car
  1: motorcycle
  2: bus
  3: truck
  4: person
```

Cada fila de etiqueta: `clase centro_x centro_y ancho alto`, coordenadas normalizadas entre 0 y 1. Mantener los nombres ingleses: el procesador traduce las etiquetas, y no supone que el ID 0 siempre es una persona. Se admiten subconjuntos de estas clases; un modelo sin `person` no permite evaluar esa regla.

## Comprobar, entrenar y medir

Desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/train_vision.py check --data runtime/datasets/estacionamiento-v1/dataset.yaml
.\.venv\Scripts\python.exe scripts/train_vision.py train --data runtime/datasets/estacionamiento-v1/dataset.yaml --weights runtime/models/yolo26s.pt --device 0 --epochs 50 --batch 2 --imgsz 640
```

Los resultados quedan en una carpeta nueva `runtime/training/train-.../results/`; usar su `weights/best.pt` para validar. `--device cpu` evita CUDA. Reducir batch si falta memoria. Los valores son un punto de partida, no garantizan precision. Entrenar fuera del turno de monitoreo para no saturar la GPU.

```powershell
.\.venv\Scripts\python.exe scripts/train_vision.py validate --data runtime/datasets/estacionamiento-v1/dataset.yaml --weights runtime/training/train-ID/results/weights/best.pt --device 0 --imgsz 640
```

Reemplazar `train-ID` por la carpeta real devuelta. Se evalua `test`, que no debe usarse para ajustar parametros. Se conserva un manifiesto con hashes del dataset y pesos, version, opciones y metricas. Comparar precision, recall, mAP y errores por clase, luz y origen; medir aparte falsos avisos y omisiones de eventos completos.

Para continuar mejorando: crear una nueva version del dataset, mantener ejemplos anteriores y un conjunto de prueba fijo, y ejecutar `train` partiendo del `best.pt` anterior. Cada ejecucion tiene una carpeta distinta; no sobrescribe pesos previos. Este comando inicia un ajuste nuevo, no restaura el optimizador de un entrenamiento interrumpido.

Comparar v1 y v2 con las mismas clases/IDs, conjunto de prueba e `imgsz`. Los pesos COCO originales tienen 80 clases: no comparar directamente sus metricas con un dataset remapeado a 5 clases. El validador rechaza esa incompatibilidad; hace falta una evaluacion con mapeo explicito para esa linea base.

## Activacion y recuperacion

No activar automaticamente por tener un mAP mayor. Revisar casos de dia/noche, alertas y omisiones antes de decidir. Conservar el `.pt` actual. Solo despues de aprobar un candidato, cambiar `PARKVISION_MODEL_PATH` a su ruta local y reiniciar web/procesador fuera de un analisis activo. Para volver, restablecer la ruta previa y reiniciar. Los analisis existentes conservan su hash y no se reescriben; solicitar un nuevo analisis para comparar.

No cargar pesos de terceros no confiables. Mantener las condiciones AGPL/Enterprise documentadas en `VISION.md`; no se modifica la licencia del proyecto. El script desactiva integraciones, AMP automatico y conexiones de red en su propio proceso; una dependencia que intente conectar falla en vez de descargar.

Referencias: [entrenamiento](https://docs.ultralytics.com/modes/train/), [formato YOLO](https://docs.ultralytics.com/datasets/detect/), [validacion](https://docs.ultralytics.com/modes/val/). La implementacion se ajusta a Ultralytics 8.4.157 instalado; no actualiza paquetes.
