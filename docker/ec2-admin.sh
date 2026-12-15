#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
status=$(sudo docker compose -f compose.ec2.yaml exec -T web python manage.py shell --verbosity 0 -c 'from accounts.models import User; print(User.objects.filter(is_active=True, role="admin").exists())')
case "$status" in
    True) exit 0 ;;
    False) exec sudo docker compose -f compose.ec2.yaml exec web python manage.py initial_admin ;;
    *) echo "No se pudo comprobar el administrador." >&2; exit 1 ;;
esac
