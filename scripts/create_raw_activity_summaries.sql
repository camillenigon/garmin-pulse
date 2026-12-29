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

BEGIN;

SET LOCAL ROLE garmin_migrator;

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

COMMIT;
