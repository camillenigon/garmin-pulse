SET LOCAL ROLE garmin_migrator;

CREATE VIEW core.activities AS
SELECT
            garmin_activity_id AS activity_id,

            (source_payload ->> 'startTimeLocal')
                ::timestamp AS started_at,

            COALESCE(
                source_payload -> 'activityType' ->> 'typeKey',
                'unknown'
            ) AS sport,

            (source_payload ->> 'distance')
                ::double precision / 1000.0 AS distance_km,

            (source_payload ->> 'duration')
                ::double precision / 60.0 AS duration_min,

            (source_payload ->> 'averageHR')
                ::double precision AS average_hr,

            (source_payload ->> 'maxHR')
                ::double precision AS max_hr,

            (source_payload ->> 'calories')
                ::double precision AS calories,

            (source_payload ->> 'activityTrainingLoad')
                ::double precision AS training_load

        FROM raw.activity_summaries

        ORDER BY started_at DESC;

CREATE VIEW core.daily_wellness AS
SELECT DISTINCT ON (day ->> 'calendarDate')

            (day ->> 'calendarDate')::date AS calendar_date,

            (day #>> '{movement,steps,value}')
                ::double precision AS steps,

            (day #>> '{heartRate,restingValue}')
                ::double precision AS resting_hr,

            (day #>> '{stress,avgLevel}')
                ::double precision AS stress,

            (day #>> '{bodyBattery,maxValue}')
                ::double precision AS battery_max,

            (day #>> '{bodyBattery,minValue}')
                ::double precision AS battery_min,

            (day #>> '{calories,burnedTotal}')
                ::double precision AS calories

        FROM raw.garmin_responses AS r

        CROSS JOIN LATERAL jsonb_array_elements(
            CASE
                WHEN jsonb_typeof(
                    r.source_payload -> 'data'
                ) = 'array'
                THEN r.source_payload -> 'data'
                ELSE '[]'::jsonb
            END
        ) AS d(day)

        WHERE r.dataset = 'daily_summaries'
          AND day ->> 'calendarDate' IS NOT NULL

        ORDER BY
            day ->> 'calendarDate',
            r.last_updated_at DESC,
            r.request_key DESC;

CREATE VIEW core.daily_sleep AS
SELECT DISTINCT ON (item ->> 'calendarDate')

            (item ->> 'calendarDate')::date AS calendar_date,

            (item ->> 'sleepTimeSeconds')
                ::double precision / 3600.0 AS sleep_hours,

            (item #>> '{sleepScores,overall,value}')
                ::double precision AS sleep_score,

            (item ->> 'avgHeartRate')
                ::double precision AS sleep_hr

        FROM raw.garmin_responses AS r

        CROSS JOIN LATERAL jsonb_array_elements(
            CASE
                WHEN jsonb_typeof(r.source_payload) = 'array'
                THEN r.source_payload
                ELSE '[]'::jsonb
            END
        ) AS s(item)

        WHERE r.dataset = 'sleep_summaries'
          AND item ->> 'calendarDate' IS NOT NULL
          AND item ->> 'sleepStartTimestampGMT' IS NOT NULL
          AND item ->> 'sleepEndTimestampGMT' IS NOT NULL

        ORDER BY
            item ->> 'calendarDate',
            r.last_updated_at DESC,
            r.request_key DESC;

CREATE VIEW analytics.coverage AS
SELECT
            dataset,
            COUNT(*) AS requests,

            COUNT(*) FILTER (
                WHERE status = 'success'
            ) AS stored,

            COUNT(*) FILTER (
                WHERE status = 'empty'
            ) AS empty,

            COUNT(*) FILTER (
                WHERE status = 'failed'
            ) AS failed,

            COUNT(*) FILTER (
                WHERE status = 'unavailable'
            ) AS unavailable

        FROM raw.ingestion_checkpoints

        GROUP BY dataset

        ORDER BY dataset;

CREATE VIEW analytics.inventory AS
SELECT
            (
                SELECT COUNT(*)
                FROM raw.activity_summaries
            ) AS activities,

            (
                SELECT COUNT(*)
                FROM raw.garmin_responses
            ) AS responses,

            (
                SELECT COUNT(*)
                FROM raw.activity_files
            ) AS files,

            (
                SELECT COUNT(*)
                FROM raw.ingestion_checkpoints
            ) AS checkpoints,

            pg_size_pretty(
                pg_database_size(current_database())
            ) AS database_size;


CREATE VIEW analytics.activities AS
SELECT * FROM core.activities;

CREATE VIEW ops.ingestion_status AS
SELECT
    dataset,
    request_key,
    status,
    attempt_count,
    last_attempted_at,
    completed_at
FROM raw.ingestion_checkpoints;


RESET ROLE;
