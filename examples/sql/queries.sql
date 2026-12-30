-- ============================================================
-- Garmin Pulse example queries
-- ============================================================

-- 1. Most recent daily measurements.

SELECT *
FROM analytics.daily_health
ORDER BY calendar_date DESC
LIMIT 30;


-- 2. Monthly health statistics.

SELECT *
FROM analytics.monthly_health
ORDER BY month DESC;


-- 3. Activity totals by sport.

SELECT
    sport,
    COUNT(*) AS activities,
    ROUND(SUM(distance_km)::numeric, 2) AS distance_km,
    ROUND(SUM(duration_min)::numeric, 2) AS duration_minutes
FROM analytics.activities
GROUP BY sport
ORDER BY activities DESC;


-- 4. Average sleep duration by weekday.

SELECT
    EXTRACT(ISODOW FROM calendar_date) AS weekday,
    ROUND(AVG(sleep_hours)::numeric, 2) AS average_sleep_hours,
    COUNT(sleep_hours) AS observations
FROM analytics.daily_health
GROUP BY 1
ORDER BY 1;


-- 5. Highest recorded step counts.

SELECT calendar_date, steps
FROM analytics.daily_health
WHERE steps IS NOT NULL
ORDER BY steps DESC
LIMIT 10;


-- 6. Measurement coverage.

SELECT *
FROM analytics.measurement_coverage;


-- 7. Dataset ingestion coverage.

SELECT *
FROM analytics.coverage
ORDER BY dataset;


-- 8. Monthly resting heart rate.

SELECT
    date_trunc('month', calendar_date)::date AS month,
    ROUND(AVG(resting_hr)::numeric, 2) AS average_resting_hr,
    COUNT(resting_hr) AS observations
FROM analytics.daily_health
GROUP BY 1
ORDER BY 1;


-- 9. Daily Body Battery range.

SELECT
    calendar_date,
    battery_max,
    battery_min,
    battery_range
FROM analytics.daily_health
WHERE battery_range IS NOT NULL
ORDER BY calendar_date DESC;


-- 10. Most recent recorded activities.

SELECT
    started_at,
    sport,
    distance_km,
    duration_min,
    average_hr,
    calories
FROM analytics.activities
ORDER BY started_at DESC
LIMIT 25;
