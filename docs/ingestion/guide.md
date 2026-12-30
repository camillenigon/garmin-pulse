# Garmin data ingestion

## Authentication

Obtain your own Garmin Connect Personal API key.

Configure it locally:

```bash
./garmin configure
```

The Garmin client maintains its own local authentication cache.

Keep your API key and authentication cache private.

Use only one Garmin account per database.

## Activity history

```bash
./garmin import activities
```

Activities are retrieved in pages and stored using the Garmin
activity identifier.

Repeated imports update changed activity summaries.

## Historical wellness data

```bash
./garmin import history --start 2024-01-01
```

The default datasets are daily summaries and sleep summaries.

Specify an end date:

```bash
./garmin import history --start 2024-01-01 --end 2024-12-31
```

Dates are inclusive.

## Supported ingestion datasets

List the implemented datasets:

```bash
./garmin datasets
```

### Reference datasets

- activity_types
- profile_settings
- heart_rate_zones

### Activity-specific datasets

- activity_details
- activity_workouts
- activity_files

### Daily datasets

- heart_rate
- sleep
- hrv
- spo2
- fitness_age
- food_logs
- menstrual_cycle_summary
- menstrual_cycle_day_view

### Date-range datasets

- daily_summaries
- steps
- stress
- body_battery
- sleep_summaries
- hrv_summaries
- hydration
- vo2_max
- weight_measurements
- weight_goals
- wellness_activities

The availability of each dataset depends on Garmin API support,
account permissions, connected devices and available data.

## Individual dataset import

```bash
./garmin import history --start 2024-01-01 --dataset hrv
./garmin import history --start 2024-01-01 --dataset stress
./garmin import history --start 2024-01-01 --dataset body_battery
```

## Multiple datasets

```bash
./garmin import history \
    --start 2024-01-01 \
    --dataset hrv \
    --dataset sleep \
    --dataset heart_rate
```

## Original activity archives

```bash
./garmin import activities

./garmin import history \
    --start 2024-01-01 \
    --dataset activity_files
```

Activity-specific datasets use all stored activity identifiers,
independently of the supplied date range.

## Synchronization

Refresh the most recent seven calendar days:

```bash
./garmin sync
```

Refresh the most recent 30 days:

```bash
./garmin sync --days 30
```

Refresh a specific dataset:

```bash
./garmin sync --days 14 --dataset hrv
```

By default, synchronization refreshes daily and sleep summaries.

## Forced historical refresh

```bash
./garmin import history --start 2024-01-01 --refresh
```

## Local activity import

```bash
./garmin import file /path/to/activities.json
```

Example input:

```json
[
  {
    "activityId": 123456,
    "activityType": {
      "typeKey": "running"
    },
    "distance": 5000,
    "duration": 1800,
    "startTimeLocal": "2024-01-01T09:00:00"
  }
]
```

This is synthetic data.

Complete Garmin account ZIP export ingestion is not yet implemented.

## Checkpoints

| Status | Meaning |
|---|---|
| success | Payload stored |
| empty | Request succeeded with an empty response |
| unavailable | Data unavailable or access denied |
| failed | Request failed |

Successful and empty requests are skipped during repeated historical
imports unless a refresh is requested.

## Exit codes for historical dataset ingestion

| Code | Meaning |
|---|---|
| 0 | Planned requests completed |
| 1 | Execution stopped or failed |
| 2 | Completed with unavailable or missing requests |
| 130 | Interrupted by user |

## Coverage

```bash
./garmin coverage
```

Inspect this report after interrupted or incomplete imports.
