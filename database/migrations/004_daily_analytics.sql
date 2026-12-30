-- Garmin Pulse daily and monthly analytics.

SET LOCAL ROLE garmin_migrator;

CREATE VIEW analytics.daily_health AS

WITH combined AS (
    SELECT
        calendar_date,
        w.steps,
        w.resting_hr,
        w.stress,
        w.battery_max,
        w.battery_min,
        w.calories,
        s.sleep_hours,
        s.sleep_score,
        s.sleep_hr
    FROM core.daily_wellness w
    FULL OUTER JOIN core.daily_sleep s
        USING (calendar_date)
),

clean AS (
    SELECT
        calendar_date,

        CASE WHEN steps >= 0
            THEN steps END AS steps,

        CASE WHEN resting_hr > 0
            THEN resting_hr END AS resting_hr,

        CASE WHEN stress BETWEEN 0 AND 100
            THEN stress END AS stress,

        CASE WHEN battery_max BETWEEN 0 AND 100
            THEN battery_max END AS battery_max,

        CASE WHEN battery_min BETWEEN 0 AND 100
            THEN battery_min END AS battery_min,

        CASE WHEN calories >= 0
            THEN calories END AS calories,

        CASE WHEN sleep_hours > 0 AND sleep_hours <= 24
            THEN sleep_hours END AS sleep_hours,

        CASE WHEN sleep_score BETWEEN 0 AND 100
            THEN sleep_score END AS sleep_score,

        CASE WHEN sleep_hr > 0
            THEN sleep_hr END AS sleep_hr

    FROM combined
)

SELECT
    calendar_date,
    steps,
    resting_hr,
    stress,

    CASE
        WHEN battery_min > battery_max THEN NULL
        ELSE battery_max
    END AS battery_max,

    CASE
        WHEN battery_min > battery_max THEN NULL
        ELSE battery_min
    END AS battery_min,

    CASE
        WHEN battery_max >= battery_min
        THEN battery_max - battery_min
    END AS battery_range,

    calories,
    sleep_hours,
    sleep_score,
    sleep_hr

FROM clean;


CREATE VIEW analytics.monthly_health AS

SELECT
    date_trunc('month', calendar_date)::date AS month,

    COUNT(*) AS observed_days,
    COUNT(steps) AS days_with_steps,
    COUNT(sleep_hours) AS nights_with_sleep,

    SUM(steps) AS total_steps,

    AVG(steps) AS average_steps,
    AVG(resting_hr) AS average_resting_hr,
    AVG(stress) AS average_stress,
    AVG(sleep_hours) AS average_sleep_hours,
    AVG(sleep_score) AS average_sleep_score,
    AVG(battery_max) AS average_battery_max,
    AVG(battery_min) AS average_battery_min,
    AVG(calories) AS average_calories

FROM analytics.daily_health

GROUP BY 1;


CREATE VIEW analytics.measurement_coverage AS

SELECT
    COUNT(*) AS observed_dates,
    MIN(calendar_date) AS first_date,
    MAX(calendar_date) AS latest_date,
    COUNT(steps) AS steps_days,
    COUNT(resting_hr) AS resting_hr_days,
    COUNT(stress) AS stress_days,
    COUNT(sleep_hours) AS sleep_nights,
    COUNT(sleep_score) AS sleep_score_nights,
    COUNT(battery_max) AS battery_days

FROM analytics.daily_health;

RESET ROLE;
