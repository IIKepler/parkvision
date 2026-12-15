#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
test -r ../inference_service/.env
if [ ! -e .env.app ] && [ ! -e .env.db ]; then
    password=$(openssl rand -hex 32)
    cat > .env.db <<EOF
POSTGRES_DB=parkvision
POSTGRES_USER=postgres
POSTGRES_PASSWORD=$(openssl rand -hex 32)
APP_DB_USER=parkvision
APP_DB_PASSWORD=$password
EOF
    cat > .env.app <<EOF
DJANGO_SECRET_KEY=$(openssl rand -hex 48)
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
PARKVISION_LOCAL_HTTP=true
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=55433
POSTGRES_DB=parkvision
POSTGRES_USER=parkvision
POSTGRES_PASSWORD=$password
EOF
fi
test -s .env.db
test -s .env.app
sudo docker compose -f compose.ec2.yaml up -d --build --wait --wait-timeout 180
