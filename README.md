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

From the repository root:

```bash
./install.sh
```

Installation does not require Garmin credentials.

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
