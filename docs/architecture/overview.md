# Garmin Pulse architecture

## System overview

```mermaid
flowchart TD
    A[Garmin Personal API] --> B[Python ingestion engine]
    C[Local activity JSON] --> B
    B --> D[(Raw PostgreSQL storage)]
    D --> E[Core SQL views]
    E --> F[Analytics SQL views]
    D --> G[Operational reporting]
    F --> H[SQL clients]
    F --> I[Future dashboard]
    F --> J[Future AI and MCP]
```

## Design goals

- Local-first architecture.
- Preservation of original Garmin payloads.
- Reproducible installation.
- Version-controlled database structure.
- Repeatable data ingestion.
- Clear measurement definitions.
- Independent database access.
- No mandatory dashboard or AI dependencies.

## Components

### Command-line interface

The `garmin` launcher delegates commands to the Python package.

The CLI coordinates database management, configuration and imports.

### Runtime

`runtime.py` provisions PostgreSQL, maintains local configuration,
applies migrations, checks permissions and creates recovery archives.

### Garmin connector

The Garmin Personal API client handles authentication and data retrieval.

Authentication credentials are supplied by each individual user.

### Historical ingestion

Activity ingestion retrieves paginated activity summaries.

Dataset ingestion creates a plan of requests and persists checkpoints.

Requests are processed in individual transactions.

### Raw storage

PostgreSQL stores original API responses as JSONB and original activity
archives as binary data.

### Core layer

Core SQL views extract typed measurements from raw data.

This version uses views rather than materialized measurements.

### Analytics layer

Analytical views expose daily measurements, monthly aggregations,
activity summaries and ingestion coverage.

## Schemas

| Schema | Responsibility |
|---|---|
| meta | Migration history |
| raw | Original API payloads and request checkpoints |
| core | Structured measurement views |
| analytics | Reporting and aggregate views |
| ops | Operational reporting |

## Migration lifecycle

```mermaid
flowchart TD
    A[Connect] --> B[Acquire transaction lock]
    B --> C[Read migration history]
    C --> D[Validate migration checksums]
    D --> E[Apply pending SQL]
    E --> F[Record migration]
    F --> G[Commit transaction]
    E --> H[Rollback on failure]
```

The initial migration creates the database roles and schemas.

The migration runner then creates the migration ledger.

Pending migrations and their history entries are committed together.

## Historical ingestion lifecycle

```mermaid
flowchart TD
    A[Select datasets] --> B[Build request plan]
    B --> C[Load checkpoints]
    C --> D{Already completed?}
    D -->|Yes| E[Skip unless refreshing]
    D -->|No| F[Retrieve Garmin payload]
    F --> G[Validate response]
    G --> H[Store raw payload]
    H --> I[Update checkpoint]
    I --> J[Commit]
```

## Storage semantics

Raw JSON requests are keyed by dataset and request key.

Changed responses replace earlier responses for the same request key.

Overlapping date-range responses may coexist.

The daily extraction views select the most recently updated request
for each source calendar date.

## Security boundaries

- PostgreSQL is bound to localhost.
- Database passwords are generated locally.
- Ingestion uses a non-administrative database role.
- Reporting does not have raw schema access.
- Credentials and backups are excluded from version control.
- SQL migrations and database backups must be trusted.

## Future components

The database is intended to support additional independent components:

- Streamlit dashboards.
- Measurement visualization.
- Natural-language analytics.
- Local AI inference.
- Model Context Protocol integration.
