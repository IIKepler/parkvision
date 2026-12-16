#!/usr/bin/env bash
# Installed outside the checkout. Only a reviewed admin action updates this script.
set -Eeuo pipefail
umask 077
root="$HOME/parkvision"
cd "$root/delivery"
exec 9>deploy.lock
flock -n 9 || exit 0
repo() { git --git-dir="$root/delivery/repo.git" "$@"; }
origin=git@github.com:IIKepler/parkvision.git
ref=refs/heads/main
app=parkvision-ec2
det=inference_service-detector
docker_cmd() { sudo -n docker "$@"; }
compose_files=(-f compose.ec2.yaml -f compose.vercel.yaml)
browser=no
if [[ -f "$root/app/compose.browser.yaml" ]]; then
    browser=yes
    compose_files+=(-f compose.browser.yaml)
fi
web() { (cd "$root/app" && docker_cmd compose "${compose_files[@]}" "$@"); }
detector() { (cd "$root/inference_service" && docker_cmd compose "$@"); }
start() {
    if [[ "$change_detector" == yes ]]; then
        detector up -d --no-build --wait --wait-timeout 120 detector || return 1
    fi
    web up -d --no-build --no-deps --wait --wait-timeout 150 web vercel-web live || return 1
    curl -fsS --max-time 8 -H 'Host: parkvisionia.vercel.app' -H 'X-Forwarded-Proto: https' http://127.0.0.1:18002/acceso/ >/dev/null || return 1
    if [[ "$browser" == yes ]]; then
        web exec -T vercel-web python manage.py shell --verbosity 0 -c \
            'from operations.browser_inference import ASSETS, asset_path, check_mode; check_mode(); assert all(asset_path(n).is_file() for n in (*ASSETS,"yolo26s.onnx"))' || return 1
        return 0
    fi
    curl -fsS --max-time 8 http://127.0.0.1:8091/health | grep -q '"ready":true'
}
restore() {
    docker_cmd tag "$app:previous" "$app:live" || return 1
    if [[ "$change_detector" == yes ]]; then
        docker_cmd tag "$det:previous" "$det:latest" || return 1
    fi
    start
}
if [[ -s switching ]]; then
    read -r change_detector < switching
    restore
    rm -f switching
fi
sha=$(repo ls-remote --exit-code "$origin" "$ref" | cut -f1)
[[ "$sha" =~ ^[0-9a-f]{40}$ ]]
previous=$(cat deployed 2>/dev/null || true)
[[ "$sha" != "$previous" ]] || exit 0
if [[ -s failed && $(cat failed) == "$sha" ]]; then
    echo "Versión bloqueada $sha. Revisa el registro antes de reintentar."
    exit 1
fi
repo fetch -q --depth=1 "$origin" "$ref"
[[ $(repo rev-parse FETCH_HEAD) == "$sha" ]]
paths=(Dockerfile .dockerignore requirements.txt manage.py accounts config operations static templates docker/ec2-web.sh inference_service)
change_detector=yes
if [[ -n "$previous" ]]; then
    if repo diff --quiet "$previous" "$sha" -- "${paths[@]}"; then
        echo "$sha" > deployed.tmp
        mv deployed.tmp deployed
        echo "Sin cambios de aplicación en $sha"
        exit 0
    fi
    if repo diff --quiet "$previous" "$sha" -- inference_service; then change_detector=no; fi
fi
if [[ "$browser" == yes ]]; then change_detector=no; fi
echo "Preparando $sha"
work=$(mktemp -d "$root/delivery/build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
repo archive "$sha" -- "${paths[@]}" | tar -x -C "$work"
docker_cmd build -q -t "$app:candidate" "$work"
check() {
    docker_cmd run --rm --network host --env-file "$root/app/.env.app" --cap-drop ALL \
        "$app:candidate" python manage.py "$@"
}
if ! (check check && check makemigrations --check --dry-run && check migrate --check); then
    echo "$sha" > failed
    echo "Revisa la configuración y las migraciones."
    exit 1
fi
if [[ "$change_detector" == yes ]]; then
    docker_cmd build -q -t "$det:candidate" "$work/inference_service"
    if ! docker_cmd run --rm --network none --cap-drop ALL --read-only \
        --volumes-from inference_service-detector-1:ro "$det:candidate" \
        python -c 'from inference_service.api import Detector; Detector("/models/yolo26s.onnx", "CPUExecutionProvider")'; then
        echo "$sha" > failed
        exit 1
    fi
    docker_cmd tag "$det:latest" "$det:previous"
fi
docker_cmd tag "$app:live" "$app:previous"
echo "$change_detector" > switching
if [[ "$change_detector" == yes ]]; then docker_cmd tag "$det:candidate" "$det:latest"; fi
docker_cmd tag "$app:candidate" "$app:live"
if ! start; then
    echo "$sha" > failed
    echo "Falló la comprobación. Restaurando imágenes anteriores."
    restore
    rm -f switching
    exit 1
fi
rm -f switching failed
echo "$sha" > deployed.tmp
mv deployed.tmp deployed
echo "Desplegado $sha"
