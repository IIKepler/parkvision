# Instalación y preparación local

## ¿Qué necesitas?

Para probar el proyecto en una computadora local normalmente se requiere:

- Python 3.12
- PostgreSQL
- acceso a la carpeta del proyecto
- permisos para instalar dependencias

También se puede usar una configuración de desarrollo con PostgreSQL local y una base de prueba.

## Opción sencilla en Windows

La forma más fácil de probarlo es seguir el flujo del README. El sistema prepara todo lo necesario para correr de forma local.

## Pasos principales

1. Crear el entorno virtual.
2. Instalar dependencias.
3. Preparar la base de datos.
4. Ejecutar migraciones.
5. Crear el usuario administrador inicial.
6. Arrancar la aplicación.

Ejemplo:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
& .\.venv\Scripts\python.exe scripts/configure.py --local-http --port 55432
& .\.venv\Scripts\python.exe scripts/portable_postgres.py prepare
& .\.venv\Scripts\python.exe scripts/portable_postgres.py start
& .\.venv\Scripts\python.exe manage.py migrate
& .\.venv\Scripts\python.exe manage.py initial_admin
& .\.venv\Scripts\python.exe -m uvicorn config.asgi:application --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

La aplicación queda disponible en la dirección local:

http://127.0.0.1:8000

## Importante para un entorno seguro

- No compartas secretos públicos.
- Mantén la base de datos local.
- Guarda archivos y certificados en ubicaciones protegidas.
- No uses datos reales en pruebas si no tienes permiso para hacerlo.

## Si quieres usar HTTPS

Cuando la aplicación se usa dentro de una red local más real, conviene preparar HTTPS con certificados certificados y una configuración adecuada para la red del recinto.

Esto incluye:

- certificados locales,
- host permitido,
- confianza del certificado en equipos autorizados,
- configuración de la app para uso local seguro.

## Si no tienes Internet en la máquina final

También es posible preparar el entorno offline en otra máquina con las dependencias descargadas previamente, transferirlas y luego instalar sin conexión.

La idea es simple: preparar todo antes, moverlo localmente y ejecutarlo sin depender de Internet cada vez que se arranca.

## Recomendación final

La instalación local es adecuada para pruebas y desarrollo. Para uso real dentro de un establecimiento, la configuración debe revisarse con cuidado y estar respaldada por una política de seguridad clara.