# Garmin Pulse Dashboard

Garmin Pulse provides a local-first health, wellness and activity
analytics dashboard built with Streamlit, Plotly, Pandas and PostgreSQL.

The dashboard is designed to complement the existing Garmin Pulse
ingestion engine without duplicating its data collection, authentication
or persistence logic.

Personal data remains in the existing PostgreSQL database. Dashboard
queries use read-only transactions. Synchronization is initiated
explicitly through the existing Garmin CLI and can write new data
through the ingestion engine.

---

## Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Starting the dashboard](#starting-the-dashboard)
- [Demo Mode](#demo-mode)
- [Personal Mode](#personal-mode)
- [Navigation](#navigation)
- [Date ranges](#date-ranges)
- [Health analytics](#health-analytics)
- [Activity analytics](#activity-analytics)
- [Monthly statistics](#monthly-statistics)
- [Data synchronization](#data-synchronization)
- [Database integration](#database-integration)
- [Data quality and coverage](#data-quality-and-coverage)
- [CSV exports](#csv-exports)
- [Privacy and security](#privacy-and-security)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Development roadmap](#development-roadmap)

---

## Overview

The Garmin Pulse dashboard provides an interactive interface for
exploring personal Garmin health measurements and activity history.

The application supports two independent operating modes:

| Mode | Data source | PostgreSQL required | Garmin API access |
|---|---|---|---|
| Demo Mode | Synthetic in-memory data | No | No |
| Personal Mode | Existing PostgreSQL database | Yes | Only for synchronization |

Demo Mode is enabled by default for a new dashboard session.

Personal Mode must be selected explicitly.

The application does not automatically synchronize measurements
when it starts.

---

## Features

### Dashboard

- Latest available health measurements
- Daily health trends
- Interactive Plotly charts
- Seven-day moving averages
- Recent activity summaries
- Configurable date ranges
- Custom date selection
- CSV downloads

### Health and wellness

- Daily steps
- Resting heart rate
- Sleeping heart rate
- Sleep duration
- Sleep score
- Stress
- Body Battery maximum
- Body Battery minimum
- Body Battery range
- Calories
- HRV demonstration data

### Activities

- Activity history
- Sport filtering
- Running analytics
- Walking and hiking analytics
- Cycling analytics
- Distance trends
- Duration summaries
- Average activity heart rate
- Running and walking pace
- Cycling speed
- Activity calories
- Training load values in activity tables

### Data management

- Database inventory
- Dataset coverage
- Measurement coverage
- Ingestion checkpoints
- Database diagnostics
- Manual Garmin synchronization
- Optional activity import
- Session synchronization history
- CSV exports

---

## Architecture

The dashboard uses the existing Garmin Pulse application architecture.

```mermaid
flowchart TD
    A[Garmin Connect] --> B[Garmin Pulse Ingestion Engine]
    B --> C[PostgreSQL Raw Data]
    C --> D[Core Views]
    D --> E[Analytics Views]
    C --> F[Operational Views]
    E --> G[Read-only Dashboard Provider]
    F --> G
    G --> H[Streamlit Dashboard]
    I[Synthetic Demo Provider] --> H
    H --> J[Manual Synchronization]
    J --> K[Existing Garmin CLI]
    K --> B
```

### Technology stack

| Component | Technology |
|---|---|
| Application framework | Streamlit |
| Interactive visualization | Plotly |
| Data processing | Pandas |
| Database | PostgreSQL |
| Database driver | Psycopg |
| Dependency management | uv |
| Database runtime | Docker |
| Garmin integration | Existing Garmin Pulse ingestion engine |
| Application language | Python |

### Design principles

- Local-first operation
- Reuse existing ingestion functionality
- Read-only analytical database access
- Explicit synchronization
- Separation of synthetic and personal data
- No duplicate database configuration
- No separate JavaScript frontend
- No additional database migrations required for the existing dashboard
- Transparent handling of missing measurements

---

## Prerequisites

The dashboard assumes that the Garmin Pulse project has already
been installed and configured.

Required components:

- Python environment compatible with the project
- uv
- Garmin Pulse source code
- Streamlit dashboard dependencies

Personal Mode additionally requires:

- Docker
- Running PostgreSQL container
- Existing Garmin Pulse database configuration
- Required database migrations
- Existing analytical and operational views

Synchronizing new measurements additionally requires a configured
Garmin API connection.

The current synchronization implementation uses POSIX file locking
and is intended for macOS and compatible Unix-like environments.

---

## Installation

Run commands from the Garmin Pulse repository root.

### Install registered dashboard dependencies

```bash
uv sync --group dashboard
```

If the dashboard dependency group has not yet been registered:

```bash
uv add --group dashboard \
    "streamlit>=1.55,<2" \
    "plotly>=6,<7" \
    "pandas>=2.3,<4"
```

### Verify dependencies

```bash
uv run --group dashboard python - <<'PY'
from importlib.metadata import version

for package in ["streamlit", "plotly", "pandas", "psycopg"]:
    print(f"{package}: {version(package)}")
PY
```

### Verify dashboard files

```bash
ls -l streamlit_app.py
ls -l start-dashboard.sh
ls -l src/garmin_pulse/dashboard/
```

---

## Starting the dashboard

### Recommended

```bash
./start-dashboard.sh
```

The launcher uses the project's dashboard dependency group and
starts Streamlit on the local loopback interface.

### Direct Streamlit command

```bash
uv run --group dashboard streamlit run streamlit_app.py \
    --server.address 127.0.0.1 \
    --server.port 8501
```

### Application address

```text
http://127.0.0.1:8501
```

### Stop the dashboard

Press:

```text
Ctrl+C
```

### Restart the dashboard

```bash
./start-dashboard.sh
```

Stopping the dashboard does not intentionally remove PostgreSQL
data or stop the database container.

---

## Demo Mode

Demo Mode provides an isolated synthetic dataset for exploring the
application without requiring a Garmin account or database connection.

### Enable Demo Mode

Use the sidebar toggle:

```text
Demo Mode: ON
```

### Synthetic dataset

The demonstration provider generates:

- 365 days of synthetic health measurements
- Running activities
- Walking activities
- Cycling activities
- Sleep measurements
- Resting heart rate
- Sleeping heart rate
- Stress measurements
- Body Battery measurements
- Calorie estimates
- HRV measurements
- Synthetic dataset coverage
- Synthetic database inventory
- Synthetic ingestion checkpoints

The generator uses a fixed random seed to provide reproducible
demonstration patterns, with dates relative to the current day.

### Isolation

While Demo Mode is active:

- PostgreSQL is not queried by the dashboard.
- Garmin Connect is not contacted.
- Synchronization is disabled.
- Synthetic measurements are not inserted into PostgreSQL.
- Personal measurements are not displayed.
- Demo exports contain synthetic data only.

Demo Mode is intended for development, demonstrations and interface
evaluation.

Synthetic health measurements must not be interpreted as personal
health information.

---

## Personal Mode

Personal Mode connects to the existing Garmin Pulse PostgreSQL
database.

### Enable Personal Mode

Disable the sidebar toggle:

```text
Demo Mode: OFF
```

The dashboard then uses the project's existing settings provider and
database connection implementation.

```python
from garmin_pulse.core.config import get_settings
from garmin_pulse.db.connection import get_connection

settings = get_settings()

with get_connection(settings.database) as conn:
    conn.execute("SET TRANSACTION READ ONLY")
```

No additional database credentials are required by the dashboard.

If the personal database cannot be accessed, the application displays
a connection error rather than silently replacing personal data with
synthetic measurements.

### Recommended first use

1. Start the dashboard.
2. Disable Demo Mode.
3. Select All available data.
4. Open Diagnostics.
5. Open Data Inventory.
6. Review Measurement Coverage.
7. Review Dataset Coverage.
8. Explore the health and activity dashboards.

---

## Navigation

### Overview

| Page | Description |
|---|---|
| Dashboard | Health overview, trends and recent activities |
| Daily Health | Daily wellness measurements and CSV export |

### Health

| Page | Description |
|---|---|
| Heart Rate | Resting and sleeping heart-rate measurements |
| HRV | Synthetic HRV analysis; personal analytics pending |
| Sleep | Sleep duration, sleep score and sleeping heart rate |
| Stress | Daily average stress trends |
| Body Battery | Daily maximum, minimum and range |
| Steps | Daily step measurements |
| Calories | Daily calorie measurements |

### Activities

| Page | Description |
|---|---|
| All Activities | Activity history with sport filtering |
| Running | Running distance, duration, pace and heart rate |
| Walking | Walking and hiking performance |
| Cycling | Cycling distance, duration, speed and heart rate |
| Monthly Statistics | Monthly health aggregates |

### Data management

| Page | Description |
|---|---|
| Data Inventory | Database record counts and database size |
| Dataset Coverage | Ingestion outcomes grouped by dataset |
| Measurement Coverage | Availability of individual health measurements |
| Ingestion Status | Recent persistent ingestion checkpoints |
| Sync History | Synchronizations initiated in the current browser session |
| Settings | Current dashboard and synchronization configuration |
| Diagnostics | Database connectivity and analytical view validation |

---

## Date ranges

The dashboard supports the following date selections:

- Today
- Last 7 days
- Last 30 days
- Last 90 days
- Last 180 days
- Last 365 days
- This year
- All available data
- Custom range

The default selection is Last 30 days.

Start and end dates are inclusive.

Date filters apply to health measurements, activities and monthly
statistics.

Database inventory, persistent dataset coverage, measurement coverage
and ingestion status are operational reports and are not restricted
by the selected analytical date range.

Changing the dashboard date range does not trigger Garmin
synchronization.

---

## Health analytics

Health analytics use the following PostgreSQL view:

```sql
analytics.daily_health
```

### Measurement definitions

| Measurement | Database column | Unit |
|---|---|---|
| Calendar date | `calendar_date` | Date |
| Steps | `steps` | Steps |
| Resting heart rate | `resting_hr` | bpm |
| Stress | `stress` | 0–100 |
| Body Battery maximum | `battery_max` | 0–100 |
| Body Battery minimum | `battery_min` | 0–100 |
| Body Battery range | `battery_range` | Points |
| Calories | `calories` | kcal |
| Sleep duration | `sleep_hours` | Hours |
| Sleep score | `sleep_score` | 0–100 |
| Sleeping heart rate | `sleep_hr` | bpm |

### Latest measurements

Dashboard cards display the latest non-null measurement within
the selected date range.

Different measurements may have different latest observation dates.

The date of each latest available measurement is displayed beneath
its metric.

### Moving averages

Health charts may display a seven-calendar-day moving average.

The moving average requires at least five available observations
within the rolling window and is displayed when the selected series
contains at least seven observations.

Missing observations are not automatically converted to zero.

### Body Battery

Body Battery range is calculated as:

```text
Body Battery range = Daily maximum − Daily minimum
```

This value represents the difference between the observed daily
high and low.

It does not independently measure total daily charging, total daily
drain or physiological recovery.

### HRV

The ingestion engine supports the following datasets:

```text
hrv
hrv_summaries
```

However, the current `analytics.daily_health` view does not expose
personal HRV measurements.

The HRV page therefore provides synthetic measurements in Demo Mode
and an explanatory message in Personal Mode.

Personal HRV analytics require inspection of the existing Garmin
payload structure and an additional analytical view or migration.

---

## Activity analytics

Activity analytics use:

```sql
analytics.activities
```

### Activity measurements

| Measurement | Database column | Unit |
|---|---|---|
| Activity identifier | `activity_id` | Identifier |
| Start time | `started_at` | Local timestamp |
| Sport | `sport` | Activity type |
| Distance | `distance_km` | Kilometers |
| Duration | `duration_min` | Minutes |
| Average heart rate | `average_hr` | bpm |
| Maximum heart rate | `max_hr` | bpm |
| Calories | `calories` | kcal |
| Training load | `training_load` | Garmin value |

### Running

Running analytics include:

- Activity count
- Total distance
- Total duration
- Aggregate pace
- Daily distance
- Average activity heart rate
- Pace progression
- Activity history
- CSV export

### Walking

Walking analytics include walking and hiking activity types.

### Cycling

Cycling analytics include cycling and biking activity types.

### Pace calculation

```text
Pace = Duration in minutes / Distance in kilometers
```

Pace is displayed in minutes and seconds per kilometer.

Example:

```text
Distance: 10 km
Duration: 50 minutes
Pace:     5:00 min/km
```

Aggregate pace is calculated from total eligible duration divided
by total eligible distance, rather than averaging individual activity
paces.

### Cycling speed calculation

```text
Speed = Distance in kilometers / Duration in hours
```

Example:

```text
Distance: 40 km
Duration: 90 minutes
Speed:    26.67 km/h
```

Activities with missing, zero or negative distance or duration are
excluded from derived pace and speed calculations.

The dashboard uses the duration supplied by the existing activity
view. It does not independently reconstruct moving time or paused
time.

---

## Monthly statistics

Monthly statistics provide calendar-month summaries of health
measurements.

Available measurements include:

- Observed days
- Days with steps
- Nights with sleep
- Total steps
- Average daily steps
- Average resting heart rate
- Average stress
- Average sleep duration
- Average sleep score
- Average Body Battery maximum
- Average Body Battery minimum
- Average daily calories

When All available data is selected in Personal Mode, the application
uses:

```sql
analytics.monthly_health
```

For restricted date ranges, monthly statistics are calculated from
the filtered daily measurements.

Partial calendar months therefore contain only measurements within
the selected date range.

Monthly averages exclude missing values.

---

## Data synchronization

The dashboard reuses the existing Garmin Pulse CLI rather than
implementing a separate Garmin API client.

Synchronization must be initiated manually.

### Get Latest Data

1. Disable Demo Mode.
2. Expand Synchronization options in the sidebar.
3. Select the number of days to refresh.
4. Select the required datasets.
5. Optionally enable activity import.
6. Click Get Latest Data.
7. Review Dataset Coverage and Ingestion Status.

### Default configuration

| Setting | Default |
|---|---|
| Days to refresh | 7 |
| Daily summaries | Enabled |
| Sleep summaries | Enabled |
| Activity import | Disabled |
| Automatic scheduling | Disabled |

The default synchronization is equivalent to:

```bash
./garmin sync \
    --days 7 \
    --dataset daily_summaries \
    --dataset sleep_summaries
```

### Supported dashboard datasets

| Dataset | Purpose |
|---|---|
| `daily_summaries` | Daily wellness summaries |
| `sleep_summaries` | Sleep measurements |
| `heart_rate` | Heart-rate data |
| `hrv` | Heart-rate variability |
| `hrv_summaries` | HRV summaries |
| `stress` | Stress measurements |
| `body_battery` | Body Battery measurements |
| `steps` | Step measurements |
| `spo2` | Oxygen saturation measurements |
| `vo2_max` | VO₂ Max measurements |
| `weight_measurements` | Weight history |
| `hydration` | Hydration measurements |

The underlying Garmin Pulse CLI supports additional datasets that
are not currently exposed by the dashboard synchronization controls.

Selecting an ingestion dataset does not automatically create a new
analytical view or visualization.

### Refresh period

The supported wellness refresh period is between 1 and 365 days.

Example:

```bash
./garmin sync --days 30
```

### Explicit dataset selection

```bash
./garmin sync \
    --days 30 \
    --dataset daily_summaries \
    --dataset sleep_summaries \
    --dataset hrv_summaries \
    --dataset body_battery \
    --dataset stress
```

### Activity import

Optional activity synchronization invokes the existing equivalent of:

```bash
./garmin import activities
```

The existing activity import command does not accept a date range.

The selected wellness refresh period does not restrict activity
import.

### Synchronization safeguards

- Explicit user action is required.
- Synchronization is disabled in Demo Mode.
- The existing ingestion engine remains responsible for persistence.
- Dashboard synchronization uses a local file lock.
- Concurrent synchronization attempts from this dashboard are rejected.
- The CLI remains responsible for ingestion checkpoints.
- Synchronization runs in the foreground.
- Personal data is refreshed after the synchronization command returns.

The dashboard file lock does not prevent independently launched
external CLI processes from running.

A successful CLI exit code indicates that the command completed.
It does not guarantee that every individual dataset request returned
measurements.

Review Dataset Coverage for individual request outcomes.

### Refresh view versus Get Latest Data

| Action | Reads PostgreSQL | Contacts Garmin | Initiates ingestion |
|---|---|---|---|
| Refresh view in Personal Mode | Yes | No | No |
| Get Latest Data | Yes | Through CLI | Yes |
| Change date range | In Personal Mode | No | No |
| Refresh view in Demo Mode | No | No | No |

---

## Database integration

The dashboard uses the existing database connection configuration.

### Local database environment

The reference development environment uses:

| Property | Value |
|---|---|
| Database engine | PostgreSQL |
| Container | `garmin-pulse-db` |
| Host | `127.0.0.1` |
| Published port | `55432` |
| Container port | `5432` |

These values describe the reference environment. The dashboard
itself reads connection settings from the existing project
configuration rather than hardcoding these values.

### Database schemas

| Schema | Purpose |
|---|---|
| `raw` | Original Garmin payloads, files and checkpoints |
| `core` | Normalized activity and wellness measurements |
| `analytics` | Analytical views and aggregate reports |
| `ops` | Operational ingestion information |

### Analytical views

| View | Purpose |
|---|---|
| `analytics.daily_health` | Combined daily wellness and sleep |
| `analytics.activities` | Normalized activity measurements |
| `analytics.monthly_health` | Monthly wellness aggregates |
| `analytics.inventory` | Database record counts and size |
| `analytics.coverage` | Dataset ingestion outcomes |
| `analytics.measurement_coverage` | Individual measurement availability |
| `ops.ingestion_status` | Persistent ingestion checkpoint status |

### Core views

The existing analytical views depend on:

```text
core.activities
core.daily_wellness
core.daily_sleep
```

### Source tables

The underlying ingestion engine maintains:

```text
raw.activity_summaries
raw.garmin_responses
raw.activity_files
raw.ingestion_checkpoints
```

### Relevant migrations

```text
database/migrations/003_core_views.sql
database/migrations/004_daily_analytics.sql
```

### Read-only transactions

Dashboard analytical queries explicitly use:

```sql
SET TRANSACTION READ ONLY;
```

Dashboard view queries also set a local statement timeout of
60 seconds.

The reporting provider uses a predefined set of SQL queries rather
than accepting arbitrary SQL from dashboard users.

The synchronization integration is separate and invokes the
existing write-capable ingestion engine.

---

## Data quality and coverage

### Data Inventory

Data Inventory displays:

- Activity summary count
- JSON response count
- Activity file count
- Ingestion checkpoint count
- PostgreSQL database size

Inventory counts describe the complete data source and are independent
of dashboard date filters.

### Dataset Coverage

Dataset Coverage groups ingestion checkpoints by dataset.

| Status | Meaning |
|---|---|
| Stored | Checkpoints marked `success` |
| Empty | Checkpoints marked `empty` |
| Failed | Checkpoints marked `failed` |
| Unavailable | Checkpoints marked `unavailable` |

An empty response is not necessarily an ingestion error.

Dataset coverage counts requests, not necessarily days or individual
measurements.

### Measurement Coverage

Measurement Coverage reports:

- First observed date
- Latest observed date
- Number of observed dates
- Dates with steps
- Dates with resting heart rate
- Dates with stress
- Nights with sleep measurements
- Nights with sleep scores
- Dates with Body Battery measurements

Coverage is calculated as:

```text
Coverage percentage =
    Dates with measurement / Observed dates × 100
```

Observed dates are dates represented in the daily health view.

They are not necessarily every calendar date between the first
and latest observation.

### Measurement validation

The existing `analytics.daily_health` view applies the following
validation rules.

| Measurement | Accepted values |
|---|---|
| Steps | Greater than or equal to zero |
| Resting heart rate | Greater than zero |
| Stress | Between 0 and 100 |
| Body Battery | Between 0 and 100 |
| Calories | Greater than or equal to zero |
| Sleep duration | Greater than 0 and at most 24 hours |
| Sleep score | Between 0 and 100 |
| Sleeping heart rate | Greater than zero |

Body Battery values are invalidated when the daily minimum exceeds
the daily maximum.

Invalid measurements are represented as null values rather than
being silently converted into zero.

### Ingestion Status

The dashboard displays the most recent 2,000 ingestion checkpoints.

Available checkpoint fields include:

- Dataset
- Request key
- Status
- Attempt count
- Last attempted timestamp
- Completion timestamp

### Storage integrity

The existing CLI coverage report provides an additional checkpoint
storage integrity check.

```bash
./garmin coverage
```

This report verifies whether completed checkpoints have corresponding
stored responses or activity files.

The dashboard Dataset Coverage page is a summary report and does
not replace the CLI storage integrity verification.

---

## CSV exports

CSV downloads are available on supported analytical and operational
tables.

Examples include:

- Daily health measurements
- Resting heart rate
- Sleep measurements
- Stress history
- Body Battery measurements
- Steps
- Calories
- Activity history
- Monthly statistics
- Database inventory
- Dataset coverage
- Measurement coverage
- Ingestion status
- Session synchronization history

Files are exported using UTF-8 encoding.

Analytical exports reflect the applicable selected date range and
filters.

Personal CSV exports may contain sensitive health and activity
information. Store and share them appropriately.

---

## Privacy and security

Garmin Pulse is designed for local personal use.

### Local hosting

The recommended launcher binds Streamlit to:

```text
127.0.0.1:8501
```

This restricts the dashboard listener to the local loopback interface.

The launcher also disables Streamlit usage statistics collection.

```text
--browser.gatherUsageStats false
```

### Database access

- Existing database settings are reused.
- Database credentials are not displayed in dashboard widgets.
- Analytical queries use read-only transactions.
- Synchronization uses the existing Garmin ingestion engine.
- The dashboard does not require direct user entry of database passwords.

### Demo isolation

Synthetic data is generated in memory and is not written to the
personal PostgreSQL database.

### Sensitive files

Do not commit:

- Garmin API credentials
- Environment files containing secrets
- Database passwords
- Personal health exports
- Personal activity archives
- Database backups
- Local dashboard backup directories

### Network exposure

The dashboard is intended for local use and does not implement
a separate multi-user authentication system.

Do not expose it directly to the public internet.

### Health information

Garmin Pulse is a personal analytics application.

Its measurements, calculated trends and visualizations are intended
for informational purposes and are not a substitute for professional
medical assessment.

---

## Configuration

### Dashboard defaults

| Setting | Default |
|---|---|
| Host | `127.0.0.1` |
| Port | `8501` |
| Theme | Light |
| Primary color | `#DC2626` |
| Demo Mode | Enabled |
| Analytical date range | Last 30 days |
| Synchronization period | 7 days |
| Activity import | Disabled |
| Automatic synchronization | Disabled |
| Ingestion status limit | 2,000 records |
| Analytical query timeout | 60 seconds |

### Session settings

Sidebar settings apply to the current Streamlit session.

Synchronization history is stored in Streamlit session state and
is not a permanent audit log.

Persistent ingestion checkpoints remain available in PostgreSQL.

### Synchronization lock

The local synchronization lock is stored under:

```text
~/Library/Application Support/GarminPulse/dashboard/
```

Lock filename:

```text
streamlit-sync.lock
```

The lock is used to prevent overlapping synchronization jobs
initiated through the dashboard.

---

## Project structure

```text
garmin-pulse/
│
├── README.md
├── pyproject.toml
├── uv.lock
├── streamlit_app.py
├── start-dashboard.sh
│
├── docs/
│   └── dashboard.md
│
├── database/
│   └── migrations/
│       ├── 003_core_views.sql
│       └── 004_daily_analytics.sql
│
├── scripts/
│   ├── ingest_all.py
│   └── ingest_history.py
│
├── src/
│   └── garmin_pulse/
│       ├── core/
│       ├── db/
│       ├── ingestion/
│       ├── cli.py
│       ├── runtime.py
│       │
│       └── dashboard/
│           ├── __init__.py
│           ├── database.py
│           ├── demo.py
│           └── synchronization.py
│
└── local_dashboard/
    └── Previous dashboard implementation, if retained
```

### Module responsibilities

| File | Responsibility |
|---|---|
| `streamlit_app.py` | Interface, navigation, charts and analytical presentation |
| `start-dashboard.sh` | Local Streamlit application launcher |
| `dashboard/database.py` | Read-only analytical database queries |
| `dashboard/demo.py` | Synthetic demonstration dataset generator |
| `dashboard/synchronization.py` | Existing CLI synchronization integration |
| `docs/dashboard.md` | Dashboard documentation |

---

## Troubleshooting

### Dashboard does not start

Verify the dashboard dependencies:

```bash
uv sync --group dashboard
```

Then restart:

```bash
./start-dashboard.sh
```

### Permission denied

Restore launcher execution permissions:

```bash
chmod +x start-dashboard.sh
```

### PostgreSQL is unavailable

Inspect the container:

```bash
docker ps --filter name=garmin-pulse-db
```

Check PostgreSQL readiness:

```bash
docker exec garmin-pulse-db pg_isready
```

If the existing container is stopped:

```bash
docker start garmin-pulse-db
```

PostgreSQL readiness does not independently verify application-level
authentication or analytical view permissions.

Use the dashboard Diagnostics page to verify application access.

### Missing database connection settings

An error such as:

```text
missing a required argument: 'settings'
```

indicates that the database connection factory was called without
the existing configuration object.

Correct pattern:

```python
settings = get_settings()

with get_connection(settings.database) as conn:
    conn.execute("SET TRANSACTION READ ONLY")
```

Incorrect pattern:

```python
with get_connection() as conn:
    pass
```

### No health measurements displayed

1. Confirm Personal Mode is selected.
2. Select All available data.
3. Review Measurement Coverage.
4. Review Dataset Coverage.
5. Open Diagnostics.
6. Check the existing CLI coverage report.

```bash
./garmin coverage
```

### No activities displayed

Check Data Inventory and select All available data.

If activity summaries have not been imported, initiate the existing
activity import explicitly:

```bash
./garmin import activities
```

This command may contact Garmin and write activity data to PostgreSQL.

### Synchronization failed

Check the existing project configuration:

```bash
./garmin doctor
```

Inspect the existing synchronization help:

```bash
./garmin sync --help
```

To reproduce a seven-day refresh through the existing CLI:

```bash
./garmin sync \
    --days 7 \
    --dataset daily_summaries \
    --dataset sleep_summaries
```

The refresh command can contact Garmin and update the database.

### Dashboard port already in use

Run Streamlit on a different local port:

```bash
uv run --group dashboard streamlit run streamlit_app.py \
    --server.address 127.0.0.1 \
    --server.port 8502 \
    --browser.gatherUsageStats false
```

### Database diagnostics

Common PostgreSQL error codes:

| SQLSTATE | Meaning |
|---|---|
| `42P01` | Requested relation or view does not exist |
| `42501` | Insufficient database privileges |
| `28P01` | Password authentication failed |
| `3D000` | Database does not exist |
| `57014` | Query canceled, including possible statement timeout |
| `42703` | Requested column does not exist |

### Dashboard diagnostics command

The following command checks the existing analytical database
integration without initiating synchronization:

```bash
PYTHONPATH=src uv run --group dashboard python - <<'PY'
from garmin_pulse.dashboard.database import (
    check_connection,
    describe_error,
    read_view,
)

try:
    if check_connection():
        print("PostgreSQL connection: PASS")
except Exception as exc:
    print(describe_error(exc))
    raise SystemExit(1)

failed = False

for name in [
    "health",
    "activities",
    "monthly",
    "inventory",
    "coverage",
    "measurements",
    "ingestion",
    "latest",
]:
    try:
        frame = read_view(name)
        print(
            f"{name:18} PASS "
            f"({len(frame):,} rows, "
            f"{len(frame.columns)} columns)"
        )
    except Exception as exc:
        failed = True
        print(f"{name:18} FAILED")
        print(describe_error(exc))

raise SystemExit(1 if failed else 0)
PY
```

---

## Known limitations

The current dashboard implementation has the following limitations:

- Personal HRV analytics require an additional analytical view.
- Dedicated VO₂ Max analytics are not yet implemented.
- Dedicated SpO₂ analytics are not yet implemented.
- Dedicated weight and hydration analytics are not yet implemented.
- Sleep stages are not exposed by the existing dashboard.
- Intraday wellness charts are not yet implemented.
- Automatic synchronization scheduling is disabled.
- Synchronization history is session-only.
- Synchronization runs in the foreground.
- Activity import does not support a dashboard date restriction.
- Dashboard settings are not permanently persisted between sessions.
- Ingestion Status displays the latest 2,000 checkpoints.
- Dashboard analytical queries currently load complete views before
  applying most date filters in Pandas.
- The synchronization implementation depends on POSIX file locking.
- The application is designed for local single-user operation.
- AI functionality is not currently implemented.

These limitations do not prevent ingestion of datasets already
supported by the existing Garmin Pulse CLI.

---

## Development roadmap

The following items are proposed enhancements, not currently
implemented features.

### Phase 1 — Dashboard validation

- [ ] Verify dashboard dependency installation.
- [ ] Validate Demo Mode isolation.
- [ ] Verify PostgreSQL authentication.
- [ ] Validate all analytical views.
- [ ] Validate personal health measurements.
- [ ] Validate activity calculations.
- [ ] Test manual synchronization.
- [ ] Test optional activity import.
- [ ] Validate CSV exports.
- [ ] Add automated dashboard tests.

### Phase 2 — Extended health analytics

- [ ] Personal HRV analytical view
- [ ] HRV trends and personal baselines
- [ ] VO₂ Max history
- [ ] SpO₂ analytics
- [ ] Weight trends
- [ ] Hydration analytics
- [ ] Detailed sleep stages
- [ ] Intraday heart-rate measurements
- [ ] Intraday Body Battery
- [ ] Intraday stress measurements

### Phase 3 — Advanced activity analytics

- [ ] Weekly training volume
- [ ] Monthly activity statistics
- [ ] Training load trends
- [ ] Rolling training load
- [ ] Personal activity records
- [ ] Running pace progression
- [ ] Cycling performance trends
- [ ] Heart-rate zones
- [ ] Activity detail pages
- [ ] GPS route visualization
- [ ] Activity file analysis

### Phase 4 — Operational improvements

- [ ] Persistent dashboard preferences
- [ ] Persistent synchronization history
- [ ] Optional scheduled synchronization
- [ ] Background synchronization
- [ ] Progress reporting
- [ ] Detailed synchronization outcomes
- [ ] Database-side date filtering
- [ ] Query performance optimization
- [ ] Expanded data integrity reporting
- [ ] Automated application tests

### Phase 5 — AI-assisted analytics

- [ ] Natural-language data exploration
- [ ] Personal trend summaries
- [ ] Weekly activity summaries
- [ ] Monthly wellness summaries
- [ ] Personal baseline comparisons
- [ ] Measurement anomaly highlighting
- [ ] Explainable analytical insights
- [ ] Privacy-preserving AI integration

Any future AI functionality should clearly distinguish observed
measurements, calculated statistics and generated interpretations.

---

## Quick reference

| Task | Command |
|---|---|
| Install dashboard dependencies | `uv sync --group dashboard` |
| Start dashboard | `./start-dashboard.sh` |
| Stop dashboard | `Ctrl+C` |
| Check project configuration | `./garmin doctor` |
| List supported datasets | `./garmin datasets` |
| Check storage coverage | `./garmin coverage` |
| Refresh seven days | `./garmin sync --days 7` |
| Refresh thirty days | `./garmin sync --days 30` |
| Import activities | `./garmin import activities` |
| Check PostgreSQL | `docker exec garmin-pulse-db pg_isready` |

Dashboard address:

```text
http://127.0.0.1:8501
```

---

**Garmin Pulse — Local-first personal health and activity analytics.**
