#!/usr/bin/env bash
# End-to-end check of the Litestream backup and restore setup in compose.yaml (issue #18).
# Runs the real stack with `--profile backup`, but replicates to a local Docker volume instead of a
# bucket (file replica), so it needs Docker and nothing else: no bucket, no credentials.
#
#   1. start api + litestream, write a marker row, wait for it to be replicated
#   2. delete the data volume (simulated disk loss)
#   3. start again: the `restore` service must bring the database back before api starts
#   4. check the marker row is there and SQLite's integrity check passes
#
# Usage: scripts/check-backup-restore.sh   (from the repo root; cleans up after itself)
#        NO_BUILD=1 scripts/check-backup-restore.sh   reuses an existing earth-observatory:local image
set -euo pipefail
cd "$(dirname "$0")/.."

project="eo-backup-check"
override="$(mktemp --suffix=.yaml)"
marker="backup-check-$(date +%s)"
cat >"$override" <<'YAML'
services:
  api:
    ports: !reset []
  backup-dir:
    profiles: [backup]
    image: earth-observatory:local
    user: "0"
    command: ["chown", "10001", "/backup"]
    volumes: [eo-backup:/backup]
  restore:
    environment: { LITESTREAM_REPLICA_URL: "file:///backup/earth.db" }
    volumes: [eo-backup:/backup]
    depends_on: { backup-dir: { condition: service_completed_successfully } }
  litestream:
    environment: { LITESTREAM_REPLICA_URL: "file:///backup/earth.db" }
    volumes: [eo-backup:/backup]
volumes:
  eo-backup:
YAML

dc() { docker compose -p "$project" -f compose.yaml -f "$override" --profile backup "$@"; }
sql() { dc exec -T api python -c "import sqlite3, sys; c = sqlite3.connect('/data/earth.db'); print(c.execute(sys.argv[1]).fetchone()[0]); c.commit()" "$1"; }
cleanup() { dc down -v --remove-orphans >/dev/null 2>&1 || true; rm -f "$override"; }
trap cleanup EXIT

echo "== 1. start api + litestream, write a marker row"
build_flag="--build"; [ -n "${NO_BUILD:-}" ] && build_flag="--no-build"
dc up -d "$build_flag" --wait api litestream
sql "insert into source_run (source, started_at, rows_added) values ('$marker', datetime('now'), 0) returning id"
alerts_before="$(sql 'select count(*) from alert')"
echo "alerts before: $alerts_before"
sleep 5  # Litestream ships WAL changes about once a second
dc logs litestream | tail -5

echo "== 2. simulate disk loss: delete the data volume"
dc stop api worker litestream
dc rm -f api worker litestream restore
docker volume rm "${project}_eo-data"

echo "== 3. start again: restore runs before api"
dc up -d --wait api
dc logs restore | tail -5

echo "== 4. verify"
found="$(sql "select count(*) from source_run where source = '$marker'")"
alerts_after="$(sql 'select count(*) from alert')"
integrity="$(sql 'pragma integrity_check')"
echo "marker rows: $found, alerts after: $alerts_after, integrity: $integrity"
[ "$found" = "1" ] && [ "$alerts_after" = "$alerts_before" ] && [ "$integrity" = "ok" ] || { echo "FAIL"; exit 1; }

echo "== 5. restore again with data present: must leave the database alone"
dc run --rm restore | tail -2
[ "$(sql "select count(*) from source_run where source = '$marker'")" = "1" ] || { echo "FAIL"; exit 1; }
echo "PASS: backup and restore work"
