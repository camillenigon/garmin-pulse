#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"

ENGINE="${GARMIN_CONTAINER_ENGINE:-podman}"

case "$ENGINE" in
    podman|docker)
        ;;
    *)
        echo "ERROR: Unsupported container engine."
        exit 1
        ;;
esac

command -v "$ENGINE" >/dev/null
command -v openssl >/dev/null
command -v uuidgen >/dev/null

"$ENGINE" info >/dev/null

IMAGE="docker.io/library/postgres:18"

TEST_ID="$(uuidgen | tr '[:upper:]' '[:lower:]')"

NAME="garmin-pulse-test-${TEST_ID}"

TEMP="$(mktemp -d "${TMPDIR:-/tmp}/garmin-db.XXXXXXXX")"

CID=""

cleanup() {

    if [ -n "$CID" ]; then

        echo
        echo "Removing disposable PostgreSQL container..."

        "$ENGINE" rm -f -v "$CID" >/dev/null || {
            echo "WARNING: Test container cleanup failed."
            echo "$NAME"
        }

    fi

    rm -f "$TEMP/postgres.env"

    rmdir "$TEMP" 2>/dev/null || true

}

trap cleanup EXIT

echo "============================================================"
echo "       GARMIN PULSE — DATABASE INTEGRATION TEST"
echo "============================================================"

echo
echo "Runtime: $ENGINE"
echo "Image: $IMAGE"
echo "Container: $NAME"
echo "Network: isolated"
echo "Host port: none"

echo
echo "01/06 — Starting disposable PostgreSQL"

{
    echo "POSTGRES_USER=garmin_admin"
    echo "POSTGRES_DB=garmin_pulse_test"
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)"
} > "$TEMP/postgres.env"

CID="$(
    "$ENGINE" run \
        --detach \
        --name "$NAME" \
        --network none \
        --label "garmin.pulse.integration=$TEST_ID" \
        --env-file "$TEMP/postgres.env" \
        "$IMAGE"
)"

rm -f "$TEMP/postgres.env"

echo "✓ Temporary database container created"

echo
echo "02/06 — Waiting for PostgreSQL"

READY=0

for i in $(seq 1 120); do

    if "$ENGINE" exec "$CID" \
        pg_isready \
        -h 127.0.0.1 \
        -U garmin_admin \
        -d garmin_pulse_test \
        >/dev/null 2>&1
    then
        READY=1
        break
    fi

    sleep 1

done

if [ "$READY" -ne 1 ]; then
    echo "ERROR: PostgreSQL did not become ready."
    exit 1
fi

echo "✓ PostgreSQL ready"

echo
echo "03/06 — Transferring SQL files"

"$ENGINE" cp \
    database/migrations/001_foundation.sql \
    "${CID}:/tmp/001_foundation.sql"

"$ENGINE" cp \
    database/tests/001_foundation.sql \
    "${CID}:/tmp/test_001_foundation.sql"

echo "✓ SQL files transferred"

psql_test() {

    "$ENGINE" exec "$CID" \
        psql \
        -X \
        -U garmin_admin \
        -d garmin_pulse_test \
        -v ON_ERROR_STOP=1 \
        "$@"

}

echo
echo "04/06 — Applying foundation migration"

psql_test \
    --single-transaction \
    --file=/tmp/001_foundation.sql

echo "✓ Foundation migration committed"

echo
echo "05/06 — Testing database roles and permissions"

psql_test \
    --file=/tmp/test_001_foundation.sql

echo "✓ Foundation tests completed"

echo
echo "06/06 — Verifying transactional cleanup"

REMAINING="$(
    psql_test -Atc "
        SELECT COUNT(*)
        FROM pg_class c
        JOIN pg_namespace n
            ON n.oid = c.relnamespace
        WHERE n.nspname IN (
            'meta', 'raw', 'core', 'analytics', 'ops'
        )
        AND c.relname = 'foundation_test';
    "
)"

if [ "$REMAINING" != "0" ]; then
    echo "ERROR: Synthetic database objects remain."
    exit 1
fi

echo "✓ Synthetic database objects rolled back"

echo
echo "============================================================"
echo "                 DATABASE SCHEMAS"
echo "============================================================"

psql_test -c "
    SELECT
        nspname AS schema_name,
        pg_get_userbyid(nspowner) AS owner
    FROM pg_namespace
    WHERE nspname IN (
        'meta',
        'raw',
        'core',
        'analytics',
        'ops'
    )
    ORDER BY nspname;
"

echo
echo "============================================================"
echo "                  DATABASE ROLES"
echo "============================================================"

psql_test -c "
    SELECT
        rolname,
        rolcanlogin,
        rolsuper,
        rolcreatedb,
        rolcreaterole
    FROM pg_roles
    WHERE rolname LIKE 'garmin_%'
    ORDER BY rolname;
"

echo
echo "============================================================"
echo "        DATABASE FOUNDATION INTEGRATION TEST PASSED"
echo "============================================================"

echo
echo "✓ PostgreSQL 18"
echo "✓ Five application schemas"
echo "✓ Three non-administrative roles"
echo "✓ Schema ownership"
echo "✓ Default privileges"
echo "✓ Application writes"
echo "✓ Reporting access"
echo "✓ Transaction rollback"
echo
echo "No existing database volume mounted."
echo "No personal Garmin data imported."
echo "No Garmin API credentials required."
echo
