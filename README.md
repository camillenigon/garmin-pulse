# Garmin Pulse

**Your Garmin data. Your database. Your insights.**

Garmin Pulse is an independent, local-first platform for importing,
preserving and analyzing personal Garmin Connect data using PostgreSQL.

## Development status

Database and ingestion development preview.

The dashboard and AI assistant are not included in this preview.

## Features

- PostgreSQL 18
- Local persistent database
- Automated database initialization
- Version-controlled SQL migrations
- Garmin Personal API integration
- Historical activity ingestion
- Resumable historical dataset ingestion
- Recent wellness synchronization
- Local activity-summary JSON import
- Analytical SQL views
- Database backup and restoration

## Architecture

```mermaid
flowchart TD
    A[Garmin Personal API] --> B[Python ingestion]
    C[Local JSON files] --> B
    B --> D[(PostgreSQL)]
    D --> E[Raw Garmin responses]
    E --> F[Core measurements]
    F --> G[SQL analytics]
    G --> H[SQL clients]
    G --> I[Future dashboard]
    G --> J[Future AI assistant]
```

## Requirements

- macOS
- Git
- uv
- Podman with a running machine, or Docker
- Garmin Personal API key for online imports

## Quick start

Garmin Pulse currently runs from Terminal on macOS.

The application uses Python 3.14 and a local PostgreSQL 18
database managed through a container runtime.

You do not need to install PostgreSQL separately.

### 1. Install prerequisites

You will need:

- Git
- uv
- Python 3.14
- Podman with a running machine

New to these tools?

Follow the [step-by-step prerequisites guide](docs/installation/prerequisites.md).

Podman is the primary development runtime.
Docker compatibility requires independent testing.

### 2. Download Garmin Pulse

Open Terminal and run:

```bash
git clone https://github.com/camillenigon/garmin-pulse.git
cd garmin-pulse
```

### 3. Install Garmin Pulse

```bash
./install.sh
```

The installer prepares the Python environment, generates private
database credentials, provisions PostgreSQL and applies database
migrations.

No Garmin credentials are required for installation.

You do not need to create a `.env` file.

### 4. Verify installation

```bash
./garmin --version
./garmin doctor
./garmin db status
./garmin db verify
./garmin db migrations
```

The doctor command checks prerequisites.
Database verification is performed separately.

### 5. Import your first measurements

If you have a Garmin Personal API key:

```bash
./garmin configure
./garmin import activities
./garmin sync --days 30
./garmin coverage
```

Use your own Garmin account and API credentials.

### 6. Continue exploring

- [Complete installation guide](docs/installation/guide.md)
- [Your first Garmin Pulse session](docs/installation/first-run.md)
- [Everyday usage and commands](docs/usage/daily-usage.md)
- [Troubleshooting](docs/installation/troubleshooting.md)

## Configure Garmin

```bash
./garmin configure
```

Use your own Garmin Personal API key.

Use one Garmin account per database.

## Import activities

```bash
./garmin import activities
```

## Import historical wellness data

```bash
./garmin import history --start 2024-01-01
```

By default this imports daily and sleep summaries.

## Import individual datasets

```bash
./garmin import history --start 2024-01-01 --dataset hrv
./garmin import history --start 2024-01-01 --dataset heart_rate
./garmin import history --start 2024-01-01 --dataset stress
```

## Synchronize recent data

```bash
./garmin sync
./garmin sync --days 30
```

## Explore the database

```bash
./garmin datasets
./garmin coverage
./garmin db status
./garmin db migrations
```

## Example SQL

```sql
SELECT
    calendar_date,
    steps,
    resting_hr,
    sleep_hours,
    sleep_score,
    stress
FROM analytics.daily_health
ORDER BY calendar_date DESC
LIMIT 30;
```

## Database administration

```bash
./garmin db start
./garmin db stop
./garmin db verify
./garmin db migrations
./garmin db migrate
./garmin db backup
```

## Documentation

### Getting started

- [Prerequisites](docs/installation/prerequisites.md)
- [First run](docs/installation/first-run.md)
- [Everyday usage](docs/usage/daily-usage.md)
- [Developer setup](docs/installation/development.md)

### Technical documentation

- [Understanding the installation](docs/installation-walkthrough.md) — A step-by-step explanation of what happens when you run `./install.sh`, from Python dependencies to PostgreSQL initialization, migrations and database verification.
- [Installation](docs/installation/guide.md)
- [Architecture](docs/architecture/overview.md)
- [Database](docs/database/guide.md)
- [Data dictionary](docs/database/data-dictionary.md)
- [Data ingestion](docs/ingestion/guide.md)
- [Backup and recovery](docs/database/recovery.md)
- [Troubleshooting](docs/installation/troubleshooting.md)
- [Example SQL](examples/sql/queries.sql)

## Development

```bash
make check
make test-db
```

## Privacy

Garmin Pulse is designed for local installation.

Credentials are stored under `.local/`.

Database backups contain private measurements.

Never publish credentials, authentication tokens, database backups
or personal Garmin exports.

## Current limitations

- One Garmin account per database, without account identity enforcement.
- Local imports require compatible JSON activity summaries.
- Complete Garmin account ZIP exports are not yet supported.
- Dataset availability depends on the account and device.
- Raw storage retains the latest response for each request key.
- Daily analytics expose a subset of the available raw datasets.
- Docker compatibility requires independent testing.

## Disclaimer

Garmin Pulse is an independent project and is not affiliated with Garmin.

The software is intended for personal data exploration, not medical
diagnosis.

<!-- GARMIN_PULSE_DASHBOARD_START -->
## Interactive Dashboard

Garmin Pulse includes a native **Streamlit dashboard** for exploring
personal Garmin health, wellness and activity data.

The dashboard uses PostgreSQL, Pandas and interactive Plotly charts,
with an isolated synthetic Demo Mode that does not require a Garmin
account or database connection.

### Features

- Interactive health and activity dashboards
- Resting and sleeping heart-rate trends
- Sleep duration and sleep score
- Stress and Body Battery analysis
- Steps and calorie measurements
- Running, walking and cycling analytics
- Monthly health statistics
- Configurable date ranges
- Manual Garmin synchronization
- Optional activity import
- Database inventory and diagnostics
- Dataset and measurement coverage
- CSV exports
- Isolated Demo Mode with 365 days of synthetic data

### Quick start

Install the dashboard dependencies:

```bash
uv sync --group dashboard
```

Start the application:

```bash
./start-dashboard.sh
```

Open the dashboard:

```text
http://127.0.0.1:8501
```

### Operating modes

| Mode | Description |
|---|---|
| Demo Mode | Synthetic measurements without database or Garmin access |
| Personal Mode | Existing PostgreSQL health and activity data |

Demo Mode is enabled by default.

Disable Demo Mode in the sidebar to explore your personal data.

### Synchronization

Use **Get Latest Data** to refresh recent Garmin measurements using
the existing ingestion engine.

The default configuration refreshes seven days of daily wellness
and sleep summaries.

Activity import is optional.

Dashboard analytical queries use read-only database transactions.
Explicit synchronization can write data through the existing
ingestion engine.

### Documentation

See the [Dashboard documentation](docs/dashboard.md) for installation,
architecture, configuration, measurement definitions, synchronization,
database integration, troubleshooting, known limitations and the
development roadmap.

<!-- GARMIN_PULSE_DASHBOARD_END -->
