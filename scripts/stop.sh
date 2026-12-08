#!/usr/bin/env bash
# Stops what make start started: it asks scripts/start.sh to end, which stops the server, the page and Weaviate,
# and waits for it. When make start is not running, it stops Weaviate alone. Run by make stop.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."   # the repository root, where the Makefile is

if ! pkill -TERM -f 'scripts/start\.sh'; then
    echo "make start is not running; stopping Weaviate."
    make --no-print-directory weaviate-down
    exit 0
fi

deadline=$((SECONDS + 60))
while pgrep -f 'scripts/start\.sh' >/dev/null; do
    if (( SECONDS >= deadline )); then
        echo "make start has not ended after 60 seconds; see its terminal." >&2
        exit 1
    fi
    sleep 1
done
echo "Stopped the server, the page and Weaviate."
