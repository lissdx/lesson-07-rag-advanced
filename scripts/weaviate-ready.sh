#!/usr/bin/env bash
# Waits until the local Weaviate of devenv/docker/compose.yaml answers ready.
# Its address comes from [weaviate] of settings.toml through the settings module,
# the only reader of settings.toml, so no host or port is written here.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."   # the repository root, where load_settings finds settings.toml

address="$(uv run python -c 'from rag_advanced.settings import load_settings; w = load_settings().weaviate; print(f"{w.host}:{w.http_port}")')"
url="http://$address/v1/.well-known/ready"

deadline=$((SECONDS + 10))
while true; do
    if curl --silent --fail --output /dev/null --max-time 2 "$url"; then
        echo "Weaviate is ready at $url"
        exit 0
    fi
    if (( SECONDS >= deadline )); then
        echo "Weaviate is not ready at $url after 10 seconds." >&2
        echo "See its log: docker compose -f devenv/docker/compose.yaml logs weaviate" >&2
        exit 1
    fi
    sleep 2
done
