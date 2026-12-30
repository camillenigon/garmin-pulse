# Garmin Pulse database

The database implementation will use PostgreSQL 18.

## Planned schemas

| Schema | Responsibility |
|---|---|
| meta | Schema versions and installation metadata |
| raw | Original Garmin responses and archives |
| core | Normalized Garmin entities |
| analytics | Analytical SQL views |
| ops | Ingestion history and operational status |

## Directories

- migrations: ordered, version-controlled database migrations
- views: analytical SQL definitions
- tests: database validation procedures

Applied migrations must not be edited.
Structural changes require new migration files.

No personal database contents are distributed with this project.
