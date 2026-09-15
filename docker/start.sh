#!/bin/sh
set -eu
test -r /certs/server.crt || { echo 'Falta /certs/server.crt. Consulta docs/INSTALACION.md.'; exit 1; }
test -r /certs/server.key || { echo 'Falta /certs/server.key. Consulta docs/INSTALACION.md.'; exit 1; }
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec uvicorn config.asgi:application --host 0.0.0.0 --port 8443 --no-proxy-headers --ssl-certfile /certs/server.crt --ssl-keyfile /certs/server.key --no-access-log
