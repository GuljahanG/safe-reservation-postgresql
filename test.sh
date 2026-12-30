#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

docker compose -p pg18-lesson-bookings -f compose.yaml --env-file .env run \
  --rm --no-deps -T -e PYTHONPATH=/app -e BURST_LOCK="${BURST_LOCK:-1}" \
  -v "$PWD/db/init:/lab/sql:ro" -v "$PWD/tests:/lab/tests:ro" \
  api python /lab/tests/run.py
