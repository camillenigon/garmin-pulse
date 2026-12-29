CREATE TABLE IF NOT EXISTS core.activities (
    activity_key TEXT PRIMARY KEY,
    activity_date DATE NOT NULL,
    activity_type TEXT NOT NULL,
    distance_km DOUBLE PRECISION,
    duration_minutes DOUBLE PRECISION,
    avg_heart_rate DOUBLE PRECISION,
    max_heart_rate DOUBLE PRECISION,
    calories DOUBLE PRECISION,
    elevation_gain_m DOUBLE PRECISION,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS activities_date_idx
    ON core.activities(activity_date);
