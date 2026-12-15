#!/bin/sh
# Follow the current Quick Tunnel and accept only its exact hostname.
set -eu
cd "$(dirname "$0")/.."
current=""
while true; do
    started=$(sudo docker inspect -f '{{.State.StartedAt}}' parkvision-tunnel)
    host=$(sudo docker logs --since "$started" parkvision-tunnel 2>&1 |
        sed -nE 's/.*https:\/\/([a-z0-9-]+\.trycloudflare\.com).*/\1/p' | tail -1)
    if [ -n "$host" ] && [ "$host" != "$current" ]; then
        sudo env PARKVISION_PUBLIC_HOST="$host" docker compose -f compose.ec2.yaml -f compose.public.yaml up -d --no-deps public
        printf 'https://%s/acceso/\n' "$host" > ../public-url.txt
        printf 'ParkVision URL https://%s/acceso/\n' "$host" | sudo tee /dev/console
        current="$host"
    fi
    sleep 30
done
