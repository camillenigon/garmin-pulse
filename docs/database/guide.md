# Database administration

## Database connection

Use the reporting role for external database clients.

| Parameter | Value |
|---|---|
| Host | 127.0.0.1 |
| Port | 55432 |
| Database | garmin_pulse |
| Username | garmin_readonly |

The generated password is stored privately in `.local/database.json`
under `readonly_password`.

Do not publish or paste the contents of this file into issue reports.

## Database roles

| Role | Purpose |
|---|---|
| garmin_admin | Initial provisioning and administration |
| garmin_migrator | Application schema ownership |
| garmin_app | Data ingestion |
| garmin_readonly | Analytics and reporting |

## Database management

```bash
./garmin db init
./garmin db start
./garmin db stop
./garmin db status
./garmin db verify
./garmin db migrate
./garmin db migrations
./garmin db backup
```

## Migration definitions

Migration files live in `database/migrations`.

| Version | Responsibility |
|---|---|
| 001 | Database roles, schemas and permissions |
| 002 | Raw activity and Garmin response storage |
| 003 | Core measurement and operational views |
| 004 | Daily and monthly analytics |

Each file has a version number and SHA-256 checksum.

Never modify a previously applied migration.
Create a new numbered migration instead.

## Migration history

```sql
SELECT
    version,
    filename,
    applied_at,
    applied_by,
    execution_ms
FROM meta.schema_migrations
ORDER BY version;
```

Access to migration metadata requires administrative privileges.

## Transaction management

The migration engine acquires a transaction-scoped advisory lock.

Database changes and their migration history are committed atomically.

A migration checksum mismatch stops further migration execution.

## Data relationships

```mermaid
flowchart LR
    A[raw.activity_summaries] --> B[core.activities]
    B --> C[analytics.activities]
    D[raw.garmin_responses] --> E[core.daily_wellness]
    D --> F[core.daily_sleep]
    E --> G[analytics.daily_health]
    F --> G
    G --> H[analytics.monthly_health]
    G --> I[analytics.measurement_coverage]
    J[raw.ingestion_checkpoints] --> K[analytics.coverage]
    J --> L[ops.ingestion_status]
```
