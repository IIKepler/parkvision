#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py collectstatic --noinput --verbosity 0
exec uvicorn config.asgi:application --host 127.0.0.1 --port 18000 --no-proxy-headers --no-access-log
