# Data dictionary

## Physical tables

| Table | Primary key | Content |
|---|---|---|
| raw.activity_summaries | garmin_activity_id | Garmin activity JSON |
| raw.activity_files | garmin_activity_id | Original activity ZIP bytes |
| raw.garmin_responses | dataset, request_key | Original Garmin API response |
| raw.ingestion_checkpoints | dataset, request_key | Persistent ingestion status |
| meta.schema_migrations | version | Applied migration history |

## Daily health

View: `analytics.daily_health`

| Field | Unit | Definition |
|---|---|---|
| calendar_date | date | Garmin source calendar date |
| steps | steps | Daily steps |
| resting_hr | bpm | Resting heart rate |
| stress | points | Average daily stress |
| battery_max | points | Maximum Body Battery |
| battery_min | points | Minimum Body Battery |
| battery_range | points | Maximum minus minimum |
| calories | kcal | Total calories burned |
| sleep_hours | hours | Recorded sleep duration |
| sleep_score | points | Overall sleep score |
| sleep_hr | bpm | Average sleeping heart rate |

## Original Garmin JSON mapping

| Measurement | JSON path |
|---|---|
| Steps | movement.steps.value |
| Resting HR | heartRate.restingValue |
| Stress | stress.avgLevel |
| Body Battery maximum | bodyBattery.maxValue |
| Body Battery minimum | bodyBattery.minValue |
| Calories | calories.burnedTotal |
| Sleep duration | sleepTimeSeconds |
| Sleep score | sleepScores.overall.value |
| Sleeping HR | avgHeartRate |

Sleep duration is converted from seconds into hours.

Missing measurements are represented by SQL NULL.

Dates without either a wellness or sleep observation are not
automatically inserted into the daily health view.

## Activity analytics

View: `analytics.activities`

| Field | Unit |
|---|---|
| activity_id | Garmin activity identifier |
| started_at | Local activity timestamp |
| sport | Garmin activity type |
| distance_km | Kilometres |
| duration_min | Minutes |
| average_hr | bpm |
| max_hr | bpm |
| calories | kcal |
| training_load | Garmin training load |

## Monthly health

View: `analytics.monthly_health`

Monthly averages use available non-null observations.

Observation counts help identify incomplete months.

## Measurement coverage

View: `analytics.measurement_coverage`

Provides first and latest measurement dates and the number of
observations available for individual measurements.

## Data quality rules

- Negative steps and calories are excluded from daily analytics.
- Invalid sleep durations are excluded.
- Invalid Body Battery ranges are excluded.
- Missing values remain NULL.
- Raw payloads remain available for future transformations.

HRV, respiration, SpO2 and VO2 Max require additional analytical
mappings before inclusion in the daily health view.
