#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

if ! command -v docker >/dev/null || ! docker compose version >/dev/null; then
    echo "Docker Compose is unavailable. Enable Docker Desktop integration for this WSL distribution." >&2
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    echo "Cannot reach Docker. Start Docker Desktop and check WSL integration." >&2
    exit 1
fi


if [[ ! -e .env ]]; then
    password=$(openssl rand -hex 24)
    (
        umask 077
        set -o noclobber
        tr -d '\r' < .env.example | sed "s/^BOOKING_LAB_PASSWORD=$/BOOKING_LAB_PASSWORD=$password/" > .env
    )
    unset password
    echo "Created local .env. Keep this file private."
fi

lab_compose() {
    docker compose -p pg18-lesson-bookings -f compose.yaml --env-file .env "$@"
}


lab_compose config --quiet
lab_compose up -d --wait --wait-timeout 120 db
lab_compose ps db

lab_compose exec -T db sh -ec '
    export PGPASSWORD="$POSTGRES_PASSWORD"
    exec psql -X -w -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
        -v ON_ERROR_STOP=1 -P pager=off -x -f -
' < db/check.sql

lab_compose up -d --build --wait --wait-timeout 120 api
address=$(lab_compose port api 8000)
printf 'Swagger UI: http://%s/docs\n' "$address"
