#!/usr/bin/env bash
set -euo pipefail
umask 077
cd /run/parkvision-origin
base=http://169.254.169.254/latest
metadata() { curl --noproxy '*' -fsS --max-time 4 "$@"; }
token=$(metadata -X PUT -H "X-aws-ec2-metadata-token-ttl-seconds: 60" "$base/api/token")
ip=$(metadata -H "X-aws-ec2-metadata-token: $token" "$base/meta-data/public-ipv4")
python3 -c 'import ipaddress,sys; sys.exit(not ipaddress.IPv4Address(sys.argv[1]).is_global)' "$ip"
if [[ -s registered && $(cat registered) == "$ip" ]] && find registered -mmin -360 | grep -q registered; then
    exit 0
fi
stamp=$(date +%s)
printf 'parkvisionia:v1:%s:%s' "$stamp" "$ip" > notice
signature=$(openssl pkeyutl -sign -rawin -inkey "$HOME/parkvision/delivery/origin-sign.pem" -in notice | openssl base64 -A)
code=$(curl -fsS --max-time 28 -D response -o /dev/null -w '%{http_code}' \
    -X POST -H "X-ParkVision-IP: $ip" -H "X-ParkVision-Time: $stamp" \
    -H "X-ParkVision-Signature: $signature" https://parkvisionia.vercel.app/api/gateway)
[[ "$code" == 204 ]]
grep -qi '^x-parkvision-registered: yes' response
printf '%s\n' "$ip" > registered
echo 'Vercel confirmó la IP de ParkVision.'
