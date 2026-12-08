#!/usr/bin/env bash
# Starts everything the web page needs, in this terminal: the local Weaviate, then, side by side, the server
# through make dev-backend (doctor chunks and doctor subjects first) and the page through make dev.
# Ctrl+C here, make stop in another terminal, or the end of either of the two, such as the server's when doctor
# says not ready, stops all of them, Weaviate included. Run by make start.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."   # the repository root, where the Makefile is

server_pid=""
page_pid=""

stop_all() {
    trap '' INT TERM
    echo "Stopping the server, the page and Weaviate."
    # Each of the two runs in a process group of its own (set -m below), so it stops with all its children;
    # CONT lets a stopped process receive the TERM.
    for pid in "$server_pid" "$page_pid"; do
        if [[ -n "$pid" ]]; then
            kill -TERM -- "-$pid" 2>/dev/null || true
            kill -CONT -- "-$pid" 2>/dev/null || true
        fi
    done
    wait 2>/dev/null || true
    make --no-print-directory weaviate-down
}
trap stop_all EXIT
trap 'exit 130' INT
trap 'exit 0' TERM   # sent by make stop

make --no-print-directory weaviate-up
make --no-print-directory weaviate-ready

# Each runs in a process group of its own, which Ctrl+C here does not reach; stop_all stops it. Its input is
# /dev/null: a background process that reads this terminal is stopped by the system, as Vite would be.
set -m
make --no-print-directory dev-backend </dev/null &
server_pid=$!
make --no-print-directory dev </dev/null &
page_pid=$!
set +m

# Run until one of the two ends.
while kill -0 "$server_pid" 2>/dev/null && kill -0 "$page_pid" 2>/dev/null; do
    sleep 1
done
exit 1
