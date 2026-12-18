# ParkVision IA

ParkVision IA es un prototipo académico para gestionar estacionamientos privados. Permite registrar visitas, configurar plazas en un mapa y monitorear hasta cuatro cámaras MJPEG. El administrador configura el recinto, las cámaras y los usuarios. El guardia opera el monitoreo y registra las visitas.

Django sirve el panel y PostgreSQL conserva los datos. Un proceso independiente lee las cámaras y analiza los fotogramas con YOLO26s local o con un servidor privado de ONNX Runtime. El rendimiento con tres o cuatro cámaras simultáneas en EC2 queda pendiente de medición.

| Quiero… | Dónde empezar |
| --- | --- |
| Hacer una demostración con la instancia ya configurada | [Arranque en AWS](#arranque-en-aws) |
| Instalar el proyecto desde cero | [Instalación local en Windows](#instalación-local-en-windows) |
| Volver a abrir una instalación local | [Arranque local y apagado](#arranque-local-y-apagado) |
| Ver video y detecciones | [Conectar las cámaras](#conectar-las-cámaras) |
| Usar un detector separado | [Configurar ONNX](#configurar-onnx) |

## Arranque en AWS

Estos pasos corresponden al despliegue existente de ParkVision con AWS Academy, EC2, Vercel y ZeroTier. Para usar el panel basta un navegador. El PC de desarrollo puede estar apagado.

1. En AWS Academy pulsa **Start Lab**. En EC2, región Norte de Virginia, busca **ParkVision-IA**. Si está detenida, selecciona **Estado de la instancia → Iniciar instancia**. Espera a que pasen las comprobaciones de estado.
2. En cada teléfono activa ZeroTier y la transmisión de IP Webcam. Comprueba que tanto EC2 como los teléfonos estén autorizados en la misma red privada.
3. Abre [ParkVision en Vercel](https://parkvisionia.vercel.app/acceso/) e inicia sesión con tu cuenta del servidor. Si la IP pública cambió, espera a que EC2 la registre en Vercel. El servicio reintenta cada minuto.
4. Abre **Monitoreo**. El procesador intenta reanudar la sesión anterior. Si alguna tarjeta sigue desconectada, sigue los [pasos de conexión](#conectar-las-cámaras). Verifica la imagen y las detecciones en cada tarjeta antes de presentar.
5. Al terminar, detén las transmisiones. En EC2 elige **Detener instancia** y comprueba que figure como detenida antes de pulsar **End Lab**. Evita **Terminar instancia**, que elimina la instancia. Cerrar el navegador deja los recursos activos y el disco puede seguir generando costos mientras la instancia está detenida.

La sesión del laboratorio y EC2 deben permanecer activas durante la demostración. Vercel recibe las solicitudes y las reenvía a EC2. Allí se ejecutan la web, PostgreSQL, el procesador de cámaras y el detector ONNX. El acceso público al panel no requiere instalar ZeroTier en el dispositivo del espectador.

**Actualizaciones.** La instancia configurada consulta la rama `main` unos 90 segundos después de arrancar y luego periódicamente. Una actualización puede interrumpir el video. Evita publicar durante la demostración. Las migraciones pendientes requieren revisión y respaldo. Los cambios de infraestructura, pesos y pasarela se gestionan por separado. Consulta la [guía de despliegue y diagnóstico de EC2](deploy/ec2/README.md).

## Instalación local en Windows

Usa PowerShell en Windows de 64 bits con Git, Python 3.12, el lanzador `py` y `curl.exe`. Necesitas Internet para descargar dependencias, PostgreSQL y el modelo. Esta ruta usa CPU y PostgreSQL portátil. Si ya tienes el repositorio, abre PowerShell en la carpeta que contiene `manage.py` y omite la clonación.

### 1. Obtener el proyecto

```powershell
git clone https://github.com/IIKepler/parkvision.git ParkVisionIA
Set-Location .\ParkVisionIA
```

### 2. Instalar las dependencias y preparar YOLO

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -r requirements-vision.txt
& $py -m pip check
& $py scripts/prepare_vision.py
```

`requirements-vision.txt` incluye las dependencias web. El último comando descarga y verifica el SHA-256 de `runtime/models/yolo26s.pt`. El arranque habitual no descarga pesos. Para usar una GPU NVIDIA consulta [YOLO local](docs/VISION.md) antes de instalar PyTorch.

### 3. Configurar el entorno y PostgreSQL

En una instalación nueva ejecuta una vez los siguientes comandos.

```powershell
& $py scripts/configure.py --local-http --port 55432
& $py scripts/portable_postgres.py prepare
& $py scripts/portable_postgres.py start
```

El primer comando genera `.env` con secretos aleatorios a partir de [`.env.example`](.env.example). Si ya existe, el script lo conserva. Guarda las credenciales originales si ya hay datos en `runtime/pgdata`. El segundo comando prepara PostgreSQL 17.11 dentro de `runtime/` y el tercero inicia el servicio y crea la base si falta.

| Variable en `.env` | Uso local |
| --- | --- |
| `PARKVISION_LOCAL_HTTP` | `true` solo para desarrollo en `127.0.0.1`. Usa HTTPS para acceso en red. |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `127.0.0.1` y `55432` para esta instalación portátil. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Base, rol y clave de PostgreSQL. El acceso web usa cuentas independientes. |
| `PARKVISION_TIME_ZONE` | `America/Santiago` para el horario del recinto. |
| `PARKVISION_LIVE_INFERENCE` | `browser` para el navegador, `local` para el proceso Python o `remote` para la API ONNX. |
| `PARKVISION_VISION_DEVICE` | `auto` por defecto. Usa `cpu` para forzar el procesador. |

Si ya administras PostgreSQL, crea una base y un rol con permisos para aplicar las migraciones en su esquema. Configura los valores `POSTGRES_*` correspondientes en `.env` y omite todos los comandos de `portable_postgres.py`.

### 4. Crear las tablas y la primera cuenta

```powershell
& $py manage.py check
& $py manage.py migrate
& $py manage.py initial_admin
& $py manage.py runlocal
```

Sigue las instrucciones de `initial_admin` para elegir el usuario y la contraseña. El comando solo funciona cuando aún no hay un administrador activo. Entra en [el panel local](http://127.0.0.1:8000/acceso/) y usa **Perfil** para gestionar usuarios y crear la cuenta de guardia. La base local y la de AWS son independientes.

## Arranque local y apagado

En una nueva ventana de PowerShell, desde la raíz del proyecto, ejecuta lo siguiente.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/portable_postgres.py start
& $py manage.py runlocal
```

Mantén abierta la terminal. `runlocal` reúne los archivos estáticos e inicia la web y los procesadores necesarios. `runserver` por sí solo deja fuera el análisis de cámaras. Abre [http://127.0.0.1:8000/acceso/](http://127.0.0.1:8000/acceso/).

Para salir, pulsa **Ctrl+C** en esa terminal. Cuando vuelva el indicador de PowerShell, detén PostgreSQL portátil.

```powershell
& $py scripts/portable_postgres.py stop
```

## Conectar las cámaras

1. En cada teléfono inicia el servidor de **IP Webcam**. Para AWS usa la IP privada asignada al teléfono en **ZeroTier → Member Devices → ZT IP**. Para desarrollo en la misma red local puedes usar la IP del teléfono accesible desde el PC.
2. Como administrador, abre **Monitoreo**. Para una tarjeta existente usa **Configurar cámara → Guardar conexión**. Para otra señal usa **Añadir cámara → Guardar cámara**. Introduce una dirección distinta por teléfono, por ejemplo `http://10.2.147.38:8080/video`. Sustituye la IP y el puerto por los de tu dispositivo.
3. En la cámara 1 pulsa **Conectar cámara** y después **Activar análisis**. En las cámaras 2 a 4, **Conectar cámara** inicia también el análisis.
4. Comprueba que la imagen cambia y que los recuadros y conteos corresponden a cada señal. Para probar la independencia entre cámaras, desconecta una secundaria y verifica que las demás sigan actualizándose.

El equipo que ejecuta el procesador debe poder acceder al video. Mantén los puertos de las cámaras dentro de la red privada. Una plaza **Sin observación** carece de una lectura vigente y no se debe contar como libre. Consulta el [mosaico en vivo](docs/MONITOREO_MOSAICO_VIVO.md), el [mapa de plazas](docs/MAPA_ESTACIONAMIENTO.md) y las [visitas operativas](docs/VISITAS_OPERATIVAS.md).

### Celular en vertical

En **Monitoreo**, desconecta la cámara. Con una cuenta de administración marca **Vertical**. Para la primera cámara abre **Configurar cámara**, pulsa **Guardar conexión** y vuelve a conectar y activar el análisis. En las cámaras adicionales se guarda al pulsar **Conectar cámara**.

La imagen apaisada gira hacia la derecha antes del análisis. Una toma vertical normal se conserva. Si queda invertida, cambia la orientación de la app del teléfono. Configura esto antes de dibujar zonas. Para cambiar la orientación de la primera cámara con zonas habilitadas, deshabilítalas y vuelve a calibrarlas antes de usarlas.

Al actualizar una instalación anterior aplica la migración `operations.0021_camera_vertical` con `python manage.py migrate` y reinicia el procesador y el servidor web. Las cámaras existentes conservan su orientación original hasta que actives la casilla.

## Procesar las cámaras en el navegador

Para ejecutar YOLO en una pestaña visible del panel, sigue la [guía de ONNX Runtime Web](docs/YOLO_NAVEGADOR.md). Este modo sustituye la inferencia del servidor para el video en vivo. Requiere el archivo ONNX y los recursos web antes de iniciar. Si se cierran u ocultan todas las pestañas, las observaciones caducan.

## Configurar ONNX

Esta sección es opcional para desarrollo local. En el despliegue de EC2 existente, [Compose](compose.ec2.yaml) ya dirige el procesador al detector de la misma instancia en `http://127.0.0.1:8091` con tamaño de entrada 640.

Para instalar otro detector, prepara el [modelo ONNX](docs/VISION.md) y sigue la [guía del servicio](inference_service/README.md) para configurar Docker Compose, los pesos y el token privado. Comprueba que `/health` devuelva `ready: true`. En el `.env` de ParkVision configura estas variables y reinicia el procesador.

```dotenv
PARKVISION_LIVE_INFERENCE=remote
PARKVISION_ONNX_URL=https://detector.example.org
PARKVISION_ONNX_TOKEN=<token privado del detector>
```

Reemplaza los dos últimos valores. Usa HTTPS entre equipos o el túnel privado descrito en la guía. Al habilitar este modo, el procesador envía fotogramas JPEG al detector. Conserva los secretos, pesos, videos, registros y respaldos fuera de Git.

## Solución de problemas

| Síntoma | Qué revisar |
| --- | --- |
| PostgreSQL no arranca | Ejecuta `& $py scripts/portable_postgres.py status` y revisa `Get-Content runtime/postgres.log -Tail 30`. Comprueba el puerto y conserva el directorio de datos. |
| Puerto web ocupado | Prueba `& $py manage.py runlocal --port 8001` y abre el panel en ese puerto. |
| Falta el modelo local | Ejecuta `& $py scripts/prepare_vision.py` y revisa `PARKVISION_MODEL_PATH` si configuraste una ruta personalizada. |
| Vercel no responde | Comprueba la sesión del laboratorio, el estado de EC2 y el registro de la IP según la [guía de EC2](deploy/ec2/README.md). |
| Sin señal | Verifica que IP Webcam siga transmitiendo, que el servidor pueda acceder a la URL y que ambos dispositivos estén autorizados en ZeroTier si usas AWS. |
| Hay video sin detecciones | Revisa **Diagnóstico**, el estado del análisis y, en modo remoto, la disponibilidad del detector y la coincidencia del token. |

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

## Límites y licencias

El sistema detecta personas y vehículos sin identificar rostros ni patentes. La validación de ocupación en terreno y las pruebas con la maqueta siguen pendientes. Las referencias a MP4 en documentos históricos corresponden a etapas anteriores del prototipo.

El código propio aún no tiene una licencia formal asignada. Revisa las [licencias de las dependencias y los pesos](docs/DEPENDENCIAS.md) antes de una integración comercial.
