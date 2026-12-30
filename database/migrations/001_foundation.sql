-- ============================================================
-- Garmin Pulse
-- Migration: 001
-- Description: Database roles, schemas and default permissions
-- Execution: Database administrator
-- Transaction: Managed by migration runner
-- ============================================================

CREATE ROLE garmin_migrator
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

CREATE ROLE garmin_app
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

CREATE ROLE garmin_readonly
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

-- Application schemas.

CREATE SCHEMA meta AUTHORIZATION garmin_migrator;
CREATE SCHEMA raw AUTHORIZATION garmin_migrator;
CREATE SCHEMA core AUTHORIZATION garmin_migrator;
CREATE SCHEMA analytics AUTHORIZATION garmin_migrator;
CREATE SCHEMA ops AUTHORIZATION garmin_migrator;

-- Remove implicit public access.

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

REVOKE ALL ON SCHEMA meta FROM PUBLIC;
REVOKE ALL ON SCHEMA raw FROM PUBLIC;
REVOKE ALL ON SCHEMA core FROM PUBLIC;
REVOKE ALL ON SCHEMA analytics FROM PUBLIC;
REVOKE ALL ON SCHEMA ops FROM PUBLIC;

-- Application privileges.

GRANT USAGE ON SCHEMA raw TO garmin_app;
GRANT USAGE ON SCHEMA core TO garmin_app;
GRANT USAGE ON SCHEMA analytics TO garmin_app;
GRANT USAGE ON SCHEMA ops TO garmin_app;

-- Read-only reporting privileges.

GRANT USAGE ON SCHEMA core TO garmin_readonly;
GRANT USAGE ON SCHEMA analytics TO garmin_readonly;

-- Raw data default privileges.

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA raw
    GRANT SELECT, INSERT, UPDATE ON TABLES
    TO garmin_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA raw
    GRANT USAGE, SELECT ON SEQUENCES
    TO garmin_app;

-- Core data default privileges.

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA core
    GRANT SELECT, INSERT, UPDATE ON TABLES
    TO garmin_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA core
    GRANT USAGE, SELECT ON SEQUENCES
    TO garmin_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA core
    GRANT SELECT ON TABLES
    TO garmin_readonly;

-- Analytics default privileges.

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA analytics
    GRANT SELECT ON TABLES
    TO garmin_app, garmin_readonly;

-- Operational default privileges.

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA ops
    GRANT SELECT, INSERT, UPDATE ON TABLES
    TO garmin_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    IN SCHEMA ops
    GRANT USAGE, SELECT ON SEQUENCES
    TO garmin_app;

-- Functions are not publicly executable by default.

ALTER DEFAULT PRIVILEGES
    FOR ROLE garmin_migrator
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

-- Role defaults.

ALTER ROLE garmin_migrator
    SET search_path TO core, raw, analytics, ops, meta;

ALTER ROLE garmin_app
    SET search_path TO core, raw, analytics, ops;

ALTER ROLE garmin_readonly
    SET search_path TO analytics, core;

ALTER ROLE garmin_readonly
    SET default_transaction_read_only TO on;

-- Documentation.

COMMENT ON SCHEMA meta IS
    'Garmin Pulse installation and database migration metadata.';

COMMENT ON SCHEMA raw IS
    'Original Garmin responses and archived source files.';

COMMENT ON SCHEMA core IS
    'Normalized Garmin entities and measurements.';

COMMENT ON SCHEMA analytics IS
    'Analytical views and derived measurements.';

COMMENT ON SCHEMA ops IS
    'Data ingestion operations and quality monitoring.';
