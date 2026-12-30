-- Garmin Pulse foundation integration tests.

BEGIN;

DO $$
DECLARE
    item TEXT;
    actual_owner TEXT;
BEGIN

    IF current_setting('server_version_num')::INTEGER
        / 10000 <> 18 THEN

        RAISE EXCEPTION 'Expected PostgreSQL 18';

    END IF;

    RAISE NOTICE 'PASS: PostgreSQL 18';

    FOREACH item IN ARRAY ARRAY[
        'garmin_migrator',
        'garmin_app',
        'garmin_readonly'
    ]
    LOOP

        IF NOT EXISTS (
            SELECT 1
            FROM pg_roles
            WHERE rolname = item
              AND rolcanlogin
              AND NOT rolsuper
              AND NOT rolcreatedb
              AND NOT rolcreaterole
              AND NOT rolreplication
              AND NOT rolbypassrls
        ) THEN

            RAISE EXCEPTION
                'Invalid or missing role: %',
                item;

        END IF;

        RAISE NOTICE 'PASS: role %', item;

    END LOOP;

    FOREACH item IN ARRAY ARRAY[
        'meta',
        'raw',
        'core',
        'analytics',
        'ops'
    ]
    LOOP

        SELECT pg_get_userbyid(nspowner)
        INTO actual_owner
        FROM pg_namespace
        WHERE nspname = item;

        IF actual_owner IS DISTINCT FROM 'garmin_migrator'
        THEN

            RAISE EXCEPTION
                'Missing schema or incorrect owner: %',
                item;

        END IF;

        RAISE NOTICE 'PASS: schema %', item;

    END LOOP;

    IF has_schema_privilege(
        'garmin_readonly', 'raw', 'USAGE'
    ) THEN

        RAISE EXCEPTION
            'Reporting role can access raw schema';

    END IF;

    IF has_schema_privilege(
        'garmin_readonly', 'ops', 'USAGE'
    ) THEN

        RAISE EXCEPTION
            'Reporting role can access ops schema';

    END IF;

    IF has_schema_privilege(
        'garmin_app', 'meta', 'USAGE'
    ) THEN

        RAISE EXCEPTION
            'Application role can access migration metadata';

    END IF;

    RAISE NOTICE 'PASS: schema access isolation';

END
$$;

-- Create temporary test objects under the migration role.

SET LOCAL ROLE garmin_migrator;

CREATE TABLE raw.foundation_test (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    value INTEGER NOT NULL
);

CREATE TABLE core.foundation_test (
    id INTEGER PRIMARY KEY,
    value INTEGER NOT NULL
);

CREATE TABLE ops.foundation_test (
    id INTEGER PRIMARY KEY,
    value INTEGER NOT NULL
);

CREATE VIEW analytics.foundation_test AS
    SELECT id, value
    FROM core.foundation_test;

RESET ROLE;

-- Test effective privileges.

DO $$
BEGIN

    IF NOT has_table_privilege(
        'garmin_app',
        'raw.foundation_test',
        'INSERT'
    ) THEN

        RAISE EXCEPTION
            'Application cannot insert raw records';

    END IF;

    IF NOT has_table_privilege(
        'garmin_app',
        'raw.foundation_test',
        'UPDATE'
    ) THEN

        RAISE EXCEPTION
            'Application cannot update raw records';

    END IF;

    IF has_table_privilege(
        'garmin_app',
        'raw.foundation_test',
        'DELETE'
    ) THEN

        RAISE EXCEPTION
            'Application unexpectedly has DELETE privileges';

    END IF;

    IF NOT has_table_privilege(
        'garmin_readonly',
        'analytics.foundation_test',
        'SELECT'
    ) THEN

        RAISE EXCEPTION
            'Reporting role cannot read analytics';

    END IF;

    IF has_table_privilege(
        'garmin_readonly',
        'core.foundation_test',
        'INSERT'
    ) THEN

        RAISE EXCEPTION
            'Reporting role has unexpected INSERT permission';

    END IF;

    RAISE NOTICE 'PASS: default table privileges';

END
$$;

-- Simulate application writes.

SET LOCAL ROLE garmin_app;

INSERT INTO raw.foundation_test (value)
VALUES (100);

UPDATE raw.foundation_test
SET value = 200
WHERE value = 100;

INSERT INTO core.foundation_test (id, value)
VALUES (1, 200);

INSERT INTO ops.foundation_test (id, value)
VALUES (1, 200);

RESET ROLE;

-- Simulate read-only analytics.

SET LOCAL ROLE garmin_readonly;

DO $$
DECLARE
    observed INTEGER;
BEGIN

    SELECT value
    INTO observed
    FROM analytics.foundation_test
    WHERE id = 1;

    IF observed IS DISTINCT FROM 200 THEN

        RAISE EXCEPTION
            'Analytical read test failed';

    END IF;

    RAISE NOTICE 'PASS: reporting analytics query';

END
$$;

RESET ROLE;

-- No synthetic test objects should remain.

ROLLBACK;
