SET LOCAL ROLE garmin_migrator;

-- ============================================================
-- Garmin Pulse
-- Raw Garmin activity summaries
-- ============================================================
-- Purpose:
-- Preserve complete Garmin activity summary JSON objects.
--
-- Schema: raw
-- Owner: garmin_migrator
-- Application role: garmin_app
-- ============================================================





CREATE TABLE raw.activity_summaries (

    garmin_activity_id BIGINT PRIMARY KEY,

    source_payload JSONB NOT NULL,

    first_ingested_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_updated_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_activity_payload_object
        CHECK (
            jsonb_typeof(source_payload) = 'object'
        ),

    CONSTRAINT chk_activity_payload_id
        CHECK (
            source_payload ? 'activityId'
            AND jsonb_typeof(
                source_payload -> 'activityId'
            ) = 'number'
            AND (
                source_payload ->> 'activityId'
            )::BIGINT = garmin_activity_id
        )
);

-- ============================================================
-- Documentation
-- ============================================================

COMMENT ON TABLE raw.activity_summaries IS
    'Latest raw Garmin activity summary JSON for each activity.';

COMMENT ON COLUMN raw.activity_summaries.garmin_activity_id IS
    'Unique Garmin activity identifier.';

COMMENT ON COLUMN raw.activity_summaries.source_payload IS
    'Complete Garmin activity summary JSON object.';

COMMENT ON COLUMN raw.activity_summaries.first_ingested_at IS
    'Timestamp of the first successful database insertion.';

COMMENT ON COLUMN raw.activity_summaries.last_updated_at IS
    'Timestamp of the most recent source payload update.';

-- ============================================================
-- Application permissions
-- ============================================================

REVOKE ALL ON TABLE raw.activity_summaries
    FROM PUBLIC;

REVOKE ALL ON TABLE raw.activity_summaries
    FROM garmin_readonly;

REVOKE ALL ON TABLE raw.activity_summaries
    FROM garmin_app;

GRANT SELECT, INSERT, UPDATE
    ON TABLE raw.activity_summaries
    TO garmin_app;

-- ============================================================
-- Garmin Pulse
-- Comprehensive raw Garmin data storage
-- ============================================================





-- ============================================================
-- 1. Raw JSON responses
-- ============================================================

CREATE TABLE raw.garmin_responses (

    dataset TEXT NOT NULL,

    request_key TEXT NOT NULL,

    garmin_activity_id BIGINT,

    period_start DATE,

    period_end DATE,

    source_payload JSONB NOT NULL,

    first_ingested_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_updated_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_garmin_responses
        PRIMARY KEY (dataset, request_key),

    CONSTRAINT chk_garmin_dataset
        CHECK (length(trim(dataset)) > 0),

    CONSTRAINT chk_garmin_request_key
        CHECK (length(trim(request_key)) > 0),

    CONSTRAINT chk_garmin_period
        CHECK (
            period_start IS NULL
            OR period_end IS NULL
            OR period_end >= period_start
        ),

    CONSTRAINT chk_garmin_activity_id
        CHECK (
            garmin_activity_id IS NULL
            OR garmin_activity_id > 0
        )
);

CREATE INDEX idx_garmin_responses_period
    ON raw.garmin_responses (
        dataset,
        period_start,
        period_end
    );

CREATE INDEX idx_garmin_responses_activity
    ON raw.garmin_responses (
        garmin_activity_id
    )
    WHERE garmin_activity_id IS NOT NULL;

CREATE INDEX idx_garmin_responses_updated
    ON raw.garmin_responses (
        last_updated_at
    );

COMMENT ON TABLE raw.garmin_responses IS
    'Original Garmin JSON responses by dataset and request.';

COMMENT ON COLUMN raw.garmin_responses.dataset IS
    'Logical name of the Garmin dataset.';

COMMENT ON COLUMN raw.garmin_responses.request_key IS
    'Stable identifier for the activity, date, range or configuration request.';

COMMENT ON COLUMN raw.garmin_responses.source_payload IS
    'Complete decoded Garmin JSON response.';

-- ============================================================
-- 2. Original activity archives
-- ============================================================

CREATE TABLE raw.activity_files (

    garmin_activity_id BIGINT PRIMARY KEY,

    file_format TEXT NOT NULL
        DEFAULT 'zip',

    file_content BYTEA NOT NULL,

    file_size_bytes BIGINT NOT NULL,

    first_ingested_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_updated_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_activity_file_id
        CHECK (garmin_activity_id > 0),

    CONSTRAINT chk_activity_file_format
        CHECK (file_format = 'zip'),

    CONSTRAINT chk_activity_file_size
        CHECK (
            file_size_bytes > 0
            AND file_size_bytes = octet_length(file_content)
        )
);

COMMENT ON TABLE raw.activity_files IS
    'Original unmodified Garmin activity ZIP archives.';

COMMENT ON COLUMN raw.activity_files.file_content IS
    'Binary activity archive returned by Garmin.';

-- ============================================================
-- 3. Persistent ingestion checkpoints
-- ============================================================

CREATE TABLE raw.ingestion_checkpoints (

    dataset TEXT NOT NULL,

    request_key TEXT NOT NULL,

    status TEXT NOT NULL,

    attempt_count INTEGER NOT NULL
        DEFAULT 1,

    http_status INTEGER,

    error_type TEXT,

    first_attempted_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_attempted_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    completed_at TIMESTAMPTZ,

    CONSTRAINT pk_ingestion_checkpoints
        PRIMARY KEY (dataset, request_key),

    CONSTRAINT chk_checkpoint_status
        CHECK (
            status IN (
                'success',
                'empty',
                'unavailable',
                'failed'
            )
        ),

    CONSTRAINT chk_checkpoint_attempts
        CHECK (attempt_count > 0),

    CONSTRAINT chk_checkpoint_http_status
        CHECK (
            http_status IS NULL
            OR http_status BETWEEN 100 AND 599
        )
);

CREATE INDEX idx_ingestion_checkpoint_status
    ON raw.ingestion_checkpoints (
        dataset,
        status
    );

COMMENT ON TABLE raw.ingestion_checkpoints IS
    'Persistent progress tracking for resumable Garmin ingestion.';

-- ============================================================
-- 4. Application permissions
-- ============================================================

REVOKE ALL ON TABLE
    raw.garmin_responses,
    raw.activity_files,
    raw.ingestion_checkpoints
FROM PUBLIC;

REVOKE ALL ON TABLE
    raw.garmin_responses,
    raw.activity_files,
    raw.ingestion_checkpoints
FROM garmin_readonly;

REVOKE ALL ON TABLE
    raw.garmin_responses,
    raw.activity_files,
    raw.ingestion_checkpoints
FROM garmin_app;

GRANT SELECT, INSERT, UPDATE ON TABLE
    raw.garmin_responses,
    raw.activity_files,
    raw.ingestion_checkpoints
TO garmin_app;

RESET ROLE;
