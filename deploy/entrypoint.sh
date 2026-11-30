#!/bin/sh
#
# Container entrypoint for BangBang_Offline (local Docker deployment).
#
# One loopback-published HTTP port serves the game and the WebSocket bridge;
# Sixcube TCP stays on loopback inside the container. Local Windows development
# is unaffected: this script is only used by the Docker image.
set -eu

: "${PORT:=8080}"
: "${BB_NATIVE_PORT:=49119}"
: "${BB_LOG_LEVEL:=WARNING}"
: "${BB_DATABASE:=/data/bangbang.sqlite3}"
: "${BB_PREVIEW_MODE:=1}"
: "${BB_TRUST_PROXY:=1}"
: "${BB_GRACEFUL_STOP:=1}"
: "${BB_LOCAL_ASSETS_ONLY:=1}"
: "${BB_LOGIN_RATE_MAX:=20}"
: "${BB_LOGIN_RATE_WINDOW:=60}"
export BB_DATABASE BB_PREVIEW_MODE BB_TRUST_PROXY BB_GRACEFUL_STOP BB_LOCAL_ASSETS_ONLY
export BB_LOGIN_RATE_MAX BB_LOGIN_RATE_WINDOW

mkdir -p "$(dirname "$BB_DATABASE")"

if [ ! -f "$BB_DATABASE" ]; then
    # Seed the mounted volume from the bundled sample database, then revoke all
    # seeded sessions and credentials before the server accepts traffic.
    echo "[preview] seeding SQLite database at $BB_DATABASE"
    cp /app/data/bangbang.sqlite3 "$BB_DATABASE"
    rm -f "$BB_DATABASE-wal" "$BB_DATABASE-shm"
fi

python /app/deploy/preview_accounts.py

exec python /app/server/app.py \
    --html5-local \
    --bind 0.0.0.0 \
    --allow-non-loopback \
    --port "$PORT" \
    --native-port "$BB_NATIVE_PORT" \
    --log-level "$BB_LOG_LEVEL"
