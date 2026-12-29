-- ============================================================
-- Garmin Pulse
-- PostgreSQL role initialization
-- ============================================================
-- Purpose:
--   Create dedicated database roles for migrations,
--   application runtime and read-only access.
--
-- Notes:
--   - Execute as a database administrator.
--   - Existing roles are preserved.
--   - Passwords are configured separately.
-- ============================================================


-- ------------------------------------------------------------
-- 1. Database migration role
-- ------------------------------------------------------------

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_roles
        WHERE rolname = 'garmin_migrator'
    ) THEN

        CREATE ROLE garmin_migrator WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;

        RAISE NOTICE 'Role garmin_migrator created';

    ELSE
        RAISE NOTICE 'Role garmin_migrator already exists';
    END IF;
END
$$;


-- ------------------------------------------------------------
-- 2. Application runtime role
-- ------------------------------------------------------------

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_roles
        WHERE rolname = 'garmin_app'
    ) THEN

        CREATE ROLE garmin_app WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;

        RAISE NOTICE 'Role garmin_app created';

    ELSE
        RAISE NOTICE 'Role garmin_app already exists';
    END IF;
END
$$;


-- ------------------------------------------------------------
-- 3. Read-only reporting role
-- ------------------------------------------------------------

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_roles
        WHERE rolname = 'garmin_readonly'
    ) THEN

        CREATE ROLE garmin_readonly WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;

        RAISE NOTICE 'Role garmin_readonly created';

    ELSE
        RAISE NOTICE 'Role garmin_readonly already exists';
    END IF;
END
$$;