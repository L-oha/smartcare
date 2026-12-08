#!/usr/bin/env bash
set -euo pipefail

image=${1:?Supply the verified GHCR image digest}
revision=${2:?Supply the expected commit SHA}
[[ $image =~ ^ghcr\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}$ ]]
[[ $revision =~ ^[a-f0-9]{40}$ ]]

config=/opt/smartcare/runtime.env
service=smartcare-m6
backup=smartcare-m6-previous
[[ -r $config ]] || { echo "Missing $config"; exit 1; }

exec 9>/opt/smartcare/deploy.lock
flock -x 9

docker pull "$image"
if docker container inspect "$backup" >/dev/null 2>&1; then
    echo "Previous interrupted deployment needs review: $backup"
    exit 1
fi
had_previous=0
if docker container inspect "$service" >/dev/null 2>&1; then
    docker stop "$service" >/dev/null
    docker rename "$service" "$backup"
    had_previous=1
fi

rollback() {
    docker rm -f "$service" >/dev/null 2>&1 || true
    if (( had_previous )); then
        docker rename "$backup" "$service"
        docker start "$service" >/dev/null
    fi
}
trap rollback EXIT

docker run --detach --name "$service" --restart unless-stopped \
    --env-file "$config" --env PORT=8000 \
    --publish 127.0.0.1:18080:8000 --volume smartcare-m6-data:/data "$image" >/dev/null

for _ in {1..30}; do
    headers="$(curl -fsS --max-time 3 -D - -o /dev/null http://127.0.0.1:18080/api/health || true)"
    if printf '%s\n' "$headers" | tr -d '\r' | grep -iqx "X-SmartCare-Revision: $revision"; then
        trap - EXIT
        if (( had_previous )); then docker rm "$backup" >/dev/null; fi
        echo "SmartCare is serving the expected revision on the VPS."
        exit 0
    fi
    sleep 2
done
echo "VPS smoke test failed."
exit 1
