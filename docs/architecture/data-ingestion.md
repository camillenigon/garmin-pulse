# Garmin Pulse — Data Ingestion Architecture

| Document attribute | Value |
|---|---|
| Project | Garmin Pulse |
| Document | Data Ingestion Architecture |
| Version | 1.0 |
| Creation date | 2026-12-29 |
| Status | Initial architecture baseline |
| Architecture style | Modular, layered, API-first |
| Primary data source | Garmin Personal API |
| Application language | Python |
| Database | PostgreSQL |
| Container runtime | Podman |
| Deployment environment | Local development environment |

---

## Related documentation

- [System Architecture](../architecture.md)
- [Database Architecture](database.md)

## Implementation references

- [Database roles](../../infrastructure/postgres/init/01_roles.sql)
- [Database schemas](../../infrastructure/postgres/init/02_schemas.sql)
- [Database privileges](../../infrastructure/postgres/init/03_privileges.sql)
- [Database search paths](../../infrastructure/postgres/init/04_search_path.sql)
- [Core activities table](../../scripts/create_activities.sql)
- [Raw activity summaries table](../../scripts/create_raw_activity_summaries.sql)

---

## Table of contents

1. [Purpose and objectives](#1-purpose-and-objectives)
2. [Architectural principles](#2-architectural-principles)
3. [Current implementation status](#3-current-implementation-status)
4. [High-level architecture](#4-high-level-architecture)
5. [Data sources](#5-data-sources)
6. [Python application architecture](#6-python-application-architecture)
7. [Configuration management](#7-configuration-management)
8. [Authentication and API communication](#8-authentication-and-api-communication)
9. [Data ingestion pipeline](#9-data-ingestion-pipeline)
10. [Database storage architecture](#10-database-storage-architecture)
11. [Data mapping and transformation](#11-data-mapping-and-transformation)
12. [Idempotency and duplicate prevention](#12-idempotency-and-duplicate-prevention)
13. [Historical data ingestion](#13-historical-data-ingestion)
14. [Incremental synchronization](#14-incremental-synchronization)
15. [API consumption and rate limiting](#15-api-consumption-and-rate-limiting)
16. [Error handling and recovery](#16-error-handling-and-recovery)
17. [Transaction management](#17-transaction-management)
18. [Operational monitoring and logging](#18-operational-monitoring-and-logging)
19. [Security and privacy](#19-security-and-privacy)
20. [Data quality and validation](#20-data-quality-and-validation)
21. [Automation and scheduling](#21-automation-and-scheduling)
22. [Testing strategy](#22-testing-strategy)
23. [Future data sources](#23-future-data-sources)
24. [Analytics and machine learning](#24-analytics-and-machine-learning)
25. [Implementation roadmap](#25-implementation-roadmap)
26. [Architecture decision records](#26-architecture-decision-records)
27. [Acceptance criteria](#27-acceptance-criteria)

---

# 1. Purpose and objectives

## 1.1 Purpose

The Garmin Pulse data ingestion architecture defines how personal
activity and health data is retrieved, validated, stored, transformed
and made available for analytics and machine learning.

The ingestion system is responsible for establishing a reliable,
repeatable and secure connection between external Garmin data sources
and the local PostgreSQL database.

The system is designed to evolve from a manually executed personal
data import application into an automated personal fitness and health
data platform.

## 1.2 Objectives

The ingestion platform shall:

- Authenticate using the configured Garmin Personal API.
- Retrieve historical activity information.
- Retrieve newly recorded activities.
- Preserve complete logical source JSON objects.
- Prevent duplicate activity records.
- Detect changes to previously imported activities.
- Support repeatable and recoverable ingestion.
- Minimize unnecessary external API requests.
- Separate original source data from transformed data.
- Protect personal, geographical and physiological information.
- Support future health and wellness datasets.
- Provide reliable data for analytics and machine learning.
- Maintain operational visibility and data lineage.

## 1.3 Initial scope

The initial ingestion implementation is limited to:

- A single Garmin account.
- Activity summary retrieval.
- Manual command-line execution.
- Local PostgreSQL storage.
- Raw JSONB persistence.
- Structured activity transformation.
- Historical and incremental synchronization.

## 1.4 Out of scope for the initial implementation

- Multi-user account management.
- Real-time streaming.
- Distributed processing.
- Cloud deployment.
- Public-facing APIs.
- Automated medical recommendations.
- Machine learning model training.
- Original activity file processing.

These capabilities may be introduced in later phases where justified.

---

# 2. Architectural principles

## 2.1 API-first integration

Garmin Pulse uses the authorized Garmin Personal API as its initial
external data source.

The application shall use supported authentication mechanisms and
documented API capabilities.

Undocumented assumptions about pagination, measurement units,
available endpoints and rate limits must be validated before being
relied upon.

## 2.2 Extract, Load, Transform

The ingestion architecture follows an ELT approach.

1. Extract data from Garmin.
2. Load the original logical data into PostgreSQL.
3. Transform stored raw data into structured analytical records.

This approach allows transformations to be corrected or extended
without repeatedly downloading the original activity summaries.

```mermaid
flowchart LR
    A[Garmin Personal API]
    B[Extract]
    C[Load]
    D[(Raw PostgreSQL)]
    E[Transform]
    F[(Core PostgreSQL)]
    G[Analytics and ML]

    A --> B --> C --> D --> E --> F --> G
```

## 2.3 Separation of responsibilities

Each component has a clearly defined responsibility.

| Component | Responsibility |
|---|---|
| Configuration | Load and validate application settings |
| Garmin client | Communicate with Garmin |
| Authentication | Acquire and manage authorized access |
| Ingestion service | Coordinate synchronization |
| Validation | Verify incoming data |
| Repository | Persist and retrieve database records |
| Transformation | Standardize raw measurements |
| Monitoring | Record operational outcomes |
| Analytics | Derive analytical measurements |
| Machine learning | Generate features and predictions |

## 2.4 Idempotency

Executing the same ingestion operation repeatedly against unchanged
source data must not create duplicate database records or modify
unchanged records unnecessarily.

## 2.5 Source preservation

Original Garmin activity summaries are stored using PostgreSQL JSONB.

Source preservation means retaining the logical JSON content received
for each activity, including nested objects and optional attributes.

JSONB does not preserve original whitespace, object key ordering or
byte-for-byte HTTP response formatting.

The initial raw table stores the latest retrieved representation of
each activity, not an immutable history of every revision.

## 2.6 Least privilege

Routine application operations must not require PostgreSQL superuser
privileges.

Schema changes and application data access are separated through
dedicated database roles.

## 2.7 Local-first architecture

The initial application operates locally on the user's workstation.

Personal activity data is stored in a locally managed PostgreSQL
database.

External transmission of personal data beyond authorized Garmin API
communication requires a separate architectural and privacy decision.

## 2.8 Incremental evolution

The architecture should support new data sources and functionality
without requiring a complete redesign of existing ingestion modules.

Additional infrastructure should be introduced only when operational
requirements justify it.

---

# 3. Current implementation status

## 3.1 Status definitions

| Status | Meaning |
|---|---|
| Implemented | Created and available in the project |
| Verified | Implemented and successfully inspected or tested |
| Validated experimentally | Demonstrated through a temporary test |
| Planned | Approved architectural direction, not yet implemented |
| Proposed | Candidate future functionality |
| Unverified | Requires further investigation |

## 3.2 Infrastructure status

| Component | Status |
|---|---|
| Python virtual environment | Verified |
| Local project repository | Implemented |
| PostgreSQL container | Verified |
| Database roles | Verified |
| Raw schema | Verified |
| Core schema | Verified |
| Analytics schema | Verified |
| ML schema | Verified |
| Operations schema | Planned |
| Core activities table | Verified |
| Raw activity summaries table | Verified |

## 3.3 Integration status

| Component | Status |
|---|---|
| Personal API configuration | Validated experimentally |
| API authentication | Validated experimentally |
| Access token acquisition | Validated experimentally |
| Activity summary retrieval | Validated experimentally |
| Activity JSON parsing | Validated experimentally |
| Initial field inventory | Validated experimentally |
| Permanent Python API client | Planned |
| Permanent database connection module | Planned |
| Activity database insertion | Planned |
| Pagination | Unverified |
| Historical synchronization | Planned |
| Incremental synchronization | Planned |
| Automated scheduling | Proposed |

## 3.4 Initial API validation results

The first successful activity retrieval produced the following
observations.

| Measurement | Observed result |
|---|---|
| Authentication HTTP status | 200 |
| Authentication response time | 1.31 seconds |
| Activity HTTP status | 200 |
| Activity response time | 0.21 seconds |
| Requested offset | 0 |
| Requested limit | 1 |
| Activities returned | 1 |
| Activity response size | 2,566 bytes |
| JSON root type | List |
| Observed top-level attributes | 78 |
| Rate-limit headers | Not reported |
| HTTP requests executed | 2 |

These measurements represent one experimental execution.

They are not guaranteed API performance characteristics, service-level
agreements or complete schema definitions.

## 3.5 Initial database baseline

| Table | Initial record count |
|---|---:|
| raw.activity_summaries | 0 |
| core.activities | 0 |

The initial database baseline was verified on 2026-12-29.

---

# 4. High-level architecture

## 4.1 Target architecture

The following diagram represents the target ingestion architecture.

It includes existing infrastructure and planned application components.

```mermaid
flowchart TD

    subgraph EXTERNAL[External data sources]
        A[Garmin Personal API]
    end

    subgraph APPLICATION[Python application]
        B[Configuration]
        C[Authentication]
        D[Garmin API Client]
        E[Ingestion Manager]
        F[Source Validation]
        G[Database Repositories]
        H[Transformation Service]
    end

    subgraph DATABASE[PostgreSQL]
        subgraph RAW[raw schema]
            I[(activity_summaries)]
            J[(activity_details)]
            K[(activity_files)]
        end

        subgraph CORE[core schema]
            L[(activities)]
            M[(activity_laps)]
            N[(activity_samples)]
        end

        subgraph OPS[ops schema]
            O[(ingestion_runs)]
            P[(ingestion_state)]
            Q[(ingestion_batches)]
            R[(ingestion_errors)]
            S[(api_requests)]
        end

        subgraph ANALYTICS[analytics schema]
            T[(daily_summary)]
            U[(weekly_summary)]
            V[(performance_metrics)]
        end

        subgraph ML[ml schema]
            W[(training_features)]
            X[(predictions)]
        end
    end

    B --> C
    B --> D
    B --> E
    B --> G

    C --> D
    D <--> A

    E --> D
    E --> F
    F --> G

    G --> I
    G --> J
    G --> K

    E --> O
    E --> P
    E --> Q
    E --> R
    D --> S

    I --> H
    J --> H
    K --> H

    H --> L
    H --> M
    H --> N

    L --> T
    L --> U
    L --> V

    M --> V
    N --> V

    T --> W
    U --> W
    V --> W

    W --> X
```

## 4.2 Ingestion layers

| Layer | Technology | Purpose |
|---|---|---|
| Source | Garmin Personal API | External data acquisition |
| Communication | Python HTTP client | Authorized API requests |
| Orchestration | Python | Pipeline coordination |
| Validation | Python and PostgreSQL | Data integrity |
| Raw storage | PostgreSQL JSONB | Source preservation |
| Transformation | Python and SQL | Data standardization |
| Core storage | PostgreSQL | Structured domain data |
| Operational storage | PostgreSQL | Synchronization metadata |
| Analytics | PostgreSQL and Python | Aggregations and metrics |
| Machine learning | Python | Feature engineering and prediction |

## 4.3 Initial deployment architecture

```mermaid
flowchart LR

    subgraph MAC[Local macOS workstation]

        subgraph PY[Python virtual environment]
            A[Garmin Pulse CLI]
            B[Garmin Client]
            C[Ingestion Service]
            D[Database Repository]
        end

        E[Local environment configuration]

        subgraph PODMAN[Podman]
            F[(PostgreSQL)]
            G[(Persistent database storage)]
        end

        A --> C
        C --> B
        C --> D
        E --> A
        D --> F
        F --> G
    end

    H[Garmin Personal API]

    B <-->|HTTPS| H
```

The application initially runs directly inside the local Python virtual
environment while PostgreSQL runs inside Podman.

Containerizing the Python application is a possible future deployment
option and is not required for the initial implementation.

---

# 5. Data sources

## 5.1 Primary data source

The primary data source is the Garmin Personal API.

The initial integration uses authenticated activity summary requests.

## 5.2 Source dataset classification

| Dataset | Purpose | Status |
|---|---|---|
| Activity summaries | Historical activity inventory | Experimentally validated |
| Activity details | Additional activity measurements | Requires verification |
| Activity laps | Per-lap analysis | Requires verification |
| Activity samples | Time-series sensor analysis | Requires verification |
| Original activity files | Detailed activity reconstruction | Requires verification |
| Daily wellness | Daily physiological analysis | Requires verification |
| Sleep | Recovery analysis | Requires verification |
| HRV | Physiological variability | Requires verification |
| Stress | Stress analysis | Requires verification |
| Body Battery | Energy and recovery analysis | Requires verification |

Endpoint availability must be established before implementing
additional dataset connectors.

## 5.3 Activity summary structure

The observed activity summary endpoint returns a JSON list containing
activity objects.

Illustrative example using synthetic values:

```json
[
  {
    "activityId": 123456789,
    "activityName": "Synthetic Running Activity",
    "activityType": {
      "typeId": 1,
      "typeKey": "running"
    },
    "startTimeLocal": "2026-12-01 08:00:00",
    "distance": 5000.0,
    "duration": 1800.0,
    "averageHR": 145.0,
    "maxHR": 165.0
  }
]
```

This example is illustrative and does not contain personal activity
data or establish measurement units.

## 5.4 Observed data categories

| Category | Example source attributes |
|---|---|
| Identification | activityId, activityUUID |
| Classification | activityType, sportTypeId, eventType |
| Temporal | startTimeLocal, startTimeGMT, beginTimestamp |
| Performance | distance, duration, averageSpeed |
| Heart rate | averageHR, maxHR, hrTimeInZone_1 |
| Training | activityTrainingLoad, aerobicTrainingEffect |
| Energy | calories, bmrCalories |
| Recovery indicators | differenceBodyBattery |
| Movement | steps, avgStrideLength |
| Elevation | elevationGain, elevationLoss |
| Geographical | startLatitude, startLongitude |
| Metadata | manufacturer, privacy |
| Nested summaries | splitSummaries |

## 5.5 Source schema variability

The observed 78 attributes belong to a single retrieved activity.

Other activities may contain different fields depending on activity
type, recording device, sensor availability and historical source
format.

The ingestion implementation must:

- Accept additional attributes.
- Preserve unknown attributes.
- Support missing optional attributes.
- Distinguish missing values from zero.
- Distinguish JSON null from absent attributes where relevant.
- Avoid assuming that one activity represents the complete API schema.

---

# 6. Python application architecture

## 6.1 Target package structure

The following structure represents the planned application organization.

```text
garmin-pulse/
|
+-- src/
|   +-- garmin_pulse/
|       |
|       +-- __init__.py
|       |
|       +-- core/
|       |   +-- __init__.py
|       |   +-- config.py
|       |   +-- logging.py
|       |   +-- exceptions.py
|       |
|       +-- garmin/
|       |   +-- __init__.py
|       |   +-- authentication.py
|       |   +-- client.py
|       |   +-- rate_limiter.py
|       |   +-- exceptions.py
|       |
|       +-- db/
|       |   +-- __init__.py
|       |   +-- connection.py
|       |   +-- repositories/
|       |       +-- __init__.py
|       |       +-- activities.py
|       |       +-- ingestion.py
|       |
|       +-- ingestion/
|       |   +-- __init__.py
|       |   +-- activities.py
|       |   +-- pipeline.py
|       |   +-- historical.py
|       |   +-- incremental.py
|       |   +-- validation.py
|       |
|       +-- transformations/
|       |   +-- __init__.py
|       |   +-- activities.py
|       |
|       +-- analytics/
|       +-- features/
|       +-- ml/
|       +-- visualization/
|
+-- scripts/
+-- tests/
+-- docs/
+-- infrastructure/
```

This is a target structure, not an inventory of currently implemented
files.

Modules may initially be combined where appropriate to avoid premature
complexity.

## 6.2 Module responsibilities

### core/config.py

Responsible for:

- Environment configuration loading.
- Required variable validation.
- Configuration type conversion.
- Database connection settings.
- Garmin API configuration.
- Timeout and retry configuration.
- Secret-safe configuration representation.

### core/logging.py

Responsible for:

- Application logging configuration.
- Log formatting.
- Log levels.
- Sensitive data redaction.
- Correlation identifiers.

### garmin/authentication.py

Responsible for:

- Authorized token acquisition.
- Token lifecycle management.
- Authentication failure reporting.
- Token expiration handling where supported.

### garmin/client.py

Responsible for:

- HTTP communication.
- Request parameter preparation.
- Timeout configuration.
- Response handling.
- JSON decoding.
- Activity summary retrieval.

### garmin/rate_limiter.py

Responsible for:

- Configurable request pacing.
- Respecting published quotas.
- Processing retry instructions.
- Preventing uncontrolled API consumption.

### db/connection.py

Responsible for:

- PostgreSQL connection establishment.
- Connection lifecycle management.
- Transaction management.
- Database connectivity checks.

### db/repositories/activities.py

Responsible for:

- Activity insertion.
- Activity updates.
- Duplicate prevention.
- Conditional database writes.
- Activity lookup.
- Storage outcome reporting.

### ingestion/activities.py

Responsible for:

- Activity ingestion entry point.
- Command-line parameter processing.
- Pipeline initialization.
- Execution summary reporting.

### ingestion/pipeline.py

Responsible for:

- Pipeline orchestration.
- Batch coordination.
- Validation and persistence coordination.
- Failure propagation.
- Operational reporting.

### ingestion/historical.py

Responsible for:

- Historical activity pagination.
- Backfill execution.
- Batch checkpoint coordination.
- Historical reconciliation.

### ingestion/incremental.py

Responsible for:

- Previously completed synchronization state.
- Retrieval of recent activities.
- Overlapping synchronization windows.
- Detection of modified source activities.

### transformations/activities.py

Responsible for:

- Raw-to-core mapping.
- Measurement unit conversion.
- Timestamp normalization.
- Nested attribute extraction.
- Derived activity measurements.
- Transformation version management.

## 6.3 Dependency direction

Application dependencies should flow toward lower-level services.

```mermaid
flowchart TD
    A[Command Line Interface]
    B[Ingestion Pipeline]
    C[Garmin Client]
    D[Validation]
    E[Activity Repository]
    F[Transformation Service]
    G[Database Connection]
    H[Configuration]
    I[PostgreSQL]

    A --> B
    B --> C
    B --> D
    B --> E
    B --> F

    C --> H
    E --> G
    F --> G
    G --> H
    G --> I
```

The Garmin client must not contain database persistence logic.

Database repositories must not perform external Garmin API requests.

Transformation code should be independently testable without network
access.

---

# 7. Configuration management

## 7.1 Configuration strategy

Environment-specific settings are externalized from application code.

Local development configuration is stored in a private `.env` file.

The `.env.example` file documents required configuration names using
non-sensitive placeholder values.

## 7.2 Configuration categories

| Category | Examples |
|---|---|
| Database | Host, port, database name |
| Database authentication | Application username and password |
| Garmin authentication | Personal API key |
| Garmin communication | Authorized API endpoint configuration |
| HTTP | Connection and response timeouts |
| Ingestion | Page size and batch size |
| Retry | Maximum attempts and delay |
| Logging | Log level and output destination |
| Scheduling | Synchronization frequency |

Actual environment variable names must follow the existing project
configuration and will be confirmed during implementation.

## 7.3 Configuration precedence

The intended precedence is:

1. Explicit process environment variables.
2. Local `.env` configuration.
3. Safe application defaults for non-sensitive settings.

Credentials must never have hard-coded fallback values.

## 7.4 Startup validation

The application must validate required configuration before starting
external communication or database modifications.

Validation must confirm:

- Required configuration exists.
- Required credentials are not empty.
- Numeric parameters are within permitted ranges.
- Timeouts are positive.
- Requested page and batch sizes are valid.
- Database connections use the intended application role.
- External communication uses approved HTTPS destinations.

Configuration errors must identify the missing or invalid setting
without revealing its value.

---

# 8. Authentication and API communication

## 8.1 Authentication sequence

```mermaid
sequenceDiagram
    actor User
    participant CLI as Garmin Pulse
    participant Config as Configuration
    participant Auth as Authentication
    participant API as Garmin Personal API

    User->>CLI: Start ingestion
    CLI->>Config: Load configuration
    Config-->>CLI: Validated settings

    CLI->>Auth: Request authorized access
    Auth->>API: Authentication request

    alt Authentication successful
        API-->>Auth: Access token
        Auth-->>CLI: Authorized client
    else Authentication failed
        API-->>Auth: Authentication error
        Auth-->>CLI: Sanitized failure
        CLI-->>User: Ingestion stopped
    end
```

## 8.2 Authentication policy

- Personal API credentials remain outside source code.
- Access tokens should remain in process memory where practical.
- Access tokens must never appear in application logs.
- Authentication response bodies must not be logged.
- Token reuse must follow supported validity rules.
- Token expiration must be handled according to documented behavior.
- Authentication failures must not create uncontrolled retry loops.

## 8.3 HTTP communication policy

Every external request must use:

- HTTPS.
- Certificate validation.
- Explicit connection and read timeouts.
- Validated request parameters.
- Controlled retry behavior.
- Sanitized operational logging.
- Approved Garmin API destinations.

Credentials must not be forwarded to unapproved redirect destinations.

## 8.4 Activity retrieval

The experimentally validated request used:

```text
HTTP method: GET
start: 0
limit: 1
```

Observed response:

```text
HTTP status: 200
Content type: application/json;charset=UTF-8
JSON root: list
Records returned: 1
```

Further testing must establish:

- Supported maximum page size.
- Pagination ordering.
- Offset semantics.
- Empty result behavior.
- Historical data availability.
- Supported filtering parameters.
- Request quota behavior.

---

# 9. Data ingestion pipeline

## 9.1 Logical processing stages

The ingestion pipeline consists of the following stages:

1. Initialize execution.
2. Load configuration.
3. Validate configuration.
4. Verify database connectivity.
5. Authenticate with Garmin.
6. Retrieve an activity batch.
7. Validate the HTTP response.
8. Decode the JSON payload.
9. Validate individual activity objects.
10. Store raw activity records.
11. Commit successful database operations.
12. Update synchronization state where applicable.
13. Transform raw records into core records.
14. Record execution statistics.
15. Return the execution result.

## 9.2 End-to-end ingestion sequence

```mermaid
sequenceDiagram
    actor User
    participant CLI as CLI
    participant Pipeline as Ingestion Pipeline
    participant API as Garmin API
    participant Validation as Validator
    participant DB as PostgreSQL

    User->>CLI: Start activity ingestion
    CLI->>Pipeline: Initialize ingestion
    Pipeline->>DB: Verify connectivity
    DB-->>Pipeline: Connection successful

    Pipeline->>API: Authenticate
    API-->>Pipeline: Authorized access

    loop Each activity batch
        Pipeline->>API: Request activities
        API-->>Pipeline: Activity JSON array

        Pipeline->>Validation: Validate response and records
        Validation-->>Pipeline: Validation result

        alt Valid batch
            Pipeline->>DB: Begin transaction
            Pipeline->>DB: Insert or update raw records
            Pipeline->>DB: Persist checkpoint if applicable
            Pipeline->>DB: Commit transaction
            DB-->>Pipeline: Persistence outcome
        else Invalid batch
            Pipeline->>Pipeline: Record sanitized failure
            Pipeline->>Pipeline: Stop or apply recovery policy
        end
    end

    Pipeline-->>CLI: Execution summary
    CLI-->>User: Ingestion report
```

## 9.3 Initial command-line interface

The intended command-line entry point is:

```bash
.venv/bin/python -m garmin_pulse.ingestion.activities --limit 1
```

The application package must first be configured for import from the
project environment.

Proposed future commands:

```bash
# Retrieve a limited number of activities
python -m garmin_pulse.ingestion.activities --limit 10

# Historical synchronization
python -m garmin_pulse.ingestion.activities --historical

# Incremental synchronization
python -m garmin_pulse.ingestion.activities --incremental

# Validate without database writes
python -m garmin_pulse.ingestion.activities --dry-run

# Resume an interrupted historical import
python -m garmin_pulse.ingestion.activities --resume
```

These commands describe the target interface and are not yet
implemented.

Dry-run execution may still consume Garmin API requests unless an
explicit offline mode is selected.

---

# 10. Database storage architecture

## 10.1 Schema responsibilities

| Schema | Responsibility | Status |
|---|---|---|
| raw | Original logical source data | Implemented |
| core | Standardized domain data | Implemented |
| analytics | Aggregations and derived metrics | Schema implemented |
| ml | Machine learning features and results | Schema implemented |
| ops | Operational ingestion metadata | Planned |

## 10.2 Data flow

```mermaid
flowchart LR

    A[Garmin API]
    B[(raw)]
    C[Transformation]
    D[(core)]
    E[(analytics)]
    F[(ml)]
    G[Dashboards]
    H[Predictions]
    I[(ops)]

    A --> B
    B --> C
    C --> D
    D --> E
    D --> F
    E --> F
    E --> G
    F --> H

    A -. Request metadata .-> I
    B -. Load metadata .-> I
    C -. Transformation metadata .-> I
```

## 10.3 Raw activity summaries

Table:

```text
raw.activity_summaries
```

Purpose:

Preserve the latest complete logical Garmin activity summary object
for each activity.

### Implemented columns

| Column | PostgreSQL type | Nullable | Description |
|---|---|---|---|
| garmin_activity_id | BIGINT | No | Garmin source identifier |
| source_payload | JSONB | No | Complete source activity JSON |
| first_ingested_at | TIMESTAMPTZ | No | First successful insertion |
| last_updated_at | TIMESTAMPTZ | No | Most recent payload update |

### Implemented constraints

| Constraint | Purpose |
|---|---|
| activity_summaries_pkey | Prevent duplicate activity identifiers |
| chk_activity_payload_object | Require a JSON object |
| chk_activity_payload_id | Require source identifier consistency |

### Ownership

```text
Owner: garmin_migrator
```

### Direct application privileges

| Privilege | garmin_app |
|---|---|
| SELECT | Granted |
| INSERT | Granted |
| UPDATE | Granted |
| DELETE | Not granted |
| TRUNCATE | Not granted |

No direct privileges have been granted on this table to
`garmin_readonly`.

### Timestamp behavior

Both timestamp columns receive initial default values from PostgreSQL.

The ingestion repository is responsible for updating `last_updated_at`
when source content changes.

The `first_ingested_at` value must remain unchanged during updates.

## 10.4 Core activities

Table:

```text
core.activities
```

Purpose:

Store structured, normalized activity measurements for application
queries and analysis.

### Implemented columns

| Column | PostgreSQL type | Nullable |
|---|---|---|
| activity_key | TEXT | No |
| activity_date | DATE | No |
| activity_type | TEXT | No |
| distance_km | DOUBLE PRECISION | Yes |
| duration_minutes | DOUBLE PRECISION | Yes |
| avg_heart_rate | DOUBLE PRECISION | Yes |
| max_heart_rate | DOUBLE PRECISION | Yes |
| calories | DOUBLE PRECISION | Yes |
| elevation_gain_m | DOUBLE PRECISION | Yes |
| imported_at | TIMESTAMPTZ | No |

### Implemented indexes

- Primary key on `activity_key`.
- B-tree index on `activity_date`.

### Future evolution

Additional structured columns may include:

- Source activity identifier.
- Activity name.
- UTC start timestamp.
- Local start timestamp.
- Moving duration.
- Elapsed duration.
- Average speed.
- Maximum speed.
- Training load.
- Aerobic training effect.
- Anaerobic training effect.
- Heart rate zone durations.
- Step count.
- Stride length.
- Body Battery change.
- Elevation loss.

Schema evolution must be performed using version-controlled SQL
changes rather than manual production modifications.

## 10.5 Logical relationship

```mermaid
erDiagram

    RAW_ACTIVITY_SUMMARIES {
        bigint garmin_activity_id PK
        jsonb source_payload
        timestamptz first_ingested_at
        timestamptz last_updated_at
    }

    CORE_ACTIVITIES {
        text activity_key PK
        date activity_date
        text activity_type
        float distance_km
        float duration_minutes
        float avg_heart_rate
        float max_heart_rate
        float calories
        float elevation_gain_m
        timestamptz imported_at
    }

    RAW_ACTIVITY_SUMMARIES ||--o| CORE_ACTIVITIES : transforms_to
```

This relationship is logical.

There is currently no physical foreign key between the two tables.

The core activity identifier is planned to be derived deterministically
from the Garmin activity identifier.

## 10.6 Proposed future raw tables

| Table | Content |
|---|---|
| raw.activity_details | Detailed activity JSON |
| raw.activity_files | Original activity file metadata or references |
| raw.daily_summaries | Daily source summaries |
| raw.sleep | Sleep source information |
| raw.hrv | Heart rate variability information |
| raw.stress | Stress source information |
| raw.body_battery | Energy and recovery information |

These tables are not yet implemented.

Their creation depends on source availability and confirmed project
requirements.

---

# 11. Data mapping and transformation

## 11.1 Transformation strategy

Transformations operate on committed raw records.

A transformation must not require a new Garmin API request when the
required source attributes already exist in raw storage.

Transformation logic must be deterministic and independently testable.

## 11.2 Initial source-to-target mapping

| Garmin attribute | Core column | Planned transformation |
|---|---|---|
| activityId | activity_key | Deterministic text representation |
| startTimeLocal | activity_date | Extract local activity date |
| activityType.typeKey | activity_type | Extract nested classification |
| distance | distance_km | Convert verified source units to km |
| duration | duration_minutes | Convert verified source units to minutes |
| averageHR | avg_heart_rate | Validate numeric value |
| maxHR | max_heart_rate | Validate numeric value |
| calories | calories | Validate measurement semantics |
| elevationGain | elevation_gain_m | Convert verified source units to meters |
| Not applicable | imported_at | Database-generated timestamp |

## 11.3 Measurement units

The application will use explicit standardized units in the core layer.

| Measurement | Target unit |
|---|---|
| Distance | Kilometers |
| Duration | Minutes or explicitly named seconds |
| Speed | Kilometers per hour or explicitly named meters per second |
| Pace | Seconds per kilometer |
| Heart rate | Beats per minute |
| Elevation | Meters |
| Activity date | Local calendar date |
| Absolute timestamps | UTC-aware timestamp |

Source units must be verified before implementing conversion formulas.

For example, division by 1,000 is appropriate only when the source
distance has been confirmed to be represented in meters.

## 11.4 Timestamp handling

The source may contain:

- `startTimeLocal`
- `startTimeGMT`
- `endTimeGMT`
- `beginTimestamp`

Temporal processing must:

- Preserve original source values in raw storage.
- Distinguish local time from UTC.
- Avoid interpreting naive local timestamps as UTC.
- Preserve the local activity date for daily reporting.
- Validate epoch units before conversion.
- Handle daylight saving transitions.
- Support activities recorded while travelling.

## 11.5 Missing measurement handling

Missing measurements must not automatically become zero.

Examples:

| Source condition | Target handling |
|---|---|
| Missing optional measurement | NULL |
| Explicit JSON null | NULL |
| Valid numeric zero | Preserve zero |
| Invalid numeric measurement | Validation issue |
| Missing required identifier | Reject record |
| Missing required core attribute | Defer transformation or flag error |

## 11.6 Redundant source attributes

The observed Garmin payload includes apparent aliases.

| Attribute A | Attribute B |
|---|---|
| favorite | isFavorite |
| manualActivity | isManualActivity |
| decoDive | isDecoDive |
| elevationCorrected | isElevationCorrected |
| autoCalcCalories | isAutoCalcCalories |
| parent | isParent |
| pr | isPR |

Both source representations must be preserved in raw storage.

A normalized representation may be selected in the core layer after
their meanings and consistency have been verified.

---

# 12. Idempotency and duplicate prevention

## 12.1 Source identifier

For the initial single-account implementation, `activityId` is used
as the source record identifier.

The raw table primary key is:

```text
garmin_activity_id
```

A future multi-account implementation must reassess identifier scope
and may require a composite account and activity identifier.

## 12.2 Conditional UPSERT strategy

The ingestion repository will implement a parameterized conditional
UPSERT.

Illustrative PostgreSQL statement using Python-style placeholders:

```sql
INSERT INTO raw.activity_summaries AS existing (
    garmin_activity_id,
    source_payload
)
VALUES (
    %s,
    %s
)
ON CONFLICT (garmin_activity_id)
DO UPDATE SET
    source_payload = EXCLUDED.source_payload,
    last_updated_at = CURRENT_TIMESTAMP
WHERE existing.source_payload
    IS DISTINCT FROM EXCLUDED.source_payload;
```

The statement must be executed through the selected PostgreSQL driver
using bound parameters.

## 12.3 Record processing behavior

| Existing record | Incoming source | Action |
|---|---|---|
| No | Valid activity | Insert |
| Yes | Identical JSONB content | Skip |
| Yes | Modified JSONB content | Update |
| Yes | Invalid source object | Reject incoming object |
| No | Invalid identifier | Reject incoming object |

## 12.4 Decision flow

```mermaid
flowchart TD

    A[Incoming activity]
    B{Valid source object?}
    C[Record validation failure]
    D{Activity already stored?}
    E[Insert new activity]
    F{Source payload changed?}
    G[Update existing activity]
    H[Leave record unchanged]
    I[Report processing outcome]

    A --> B
    B -->|No| C
    B -->|Yes| D
    D -->|No| E
    D -->|Yes| F
    F -->|Yes| G
    F -->|No| H

    C --> I
    E --> I
    G --> I
    H --> I
```

## 12.5 Reporting requirements

Each ingestion execution should distinguish:

- Activities retrieved.
- Activities validated.
- Activities inserted.
- Activities updated.
- Activities unchanged.
- Activities rejected.
- Activities failed.

The repository must implement reliable outcome accounting.

The conditional UPSERT example alone does not completely distinguish
all insertion and update outcomes.

## 12.6 Source revision history

The initial implementation retains the latest source object.

If historical source revisions become necessary, an additional raw
history table may be introduced.

The initial design must not be described as an immutable event store.

---

# 13. Historical data ingestion

## 13.1 Objective

Retrieve all activity summaries available through the authorized
Garmin API for the configured account.

## 13.2 Historical execution stages

1. Verify configuration.
2. Verify database access.
3. Authenticate.
4. Validate pagination capabilities.
5. Initialize ingestion state.
6. Retrieve the first page.
7. Validate and persist the page.
8. Commit the page and its checkpoint.
9. Retrieve the next page.
10. Repeat until completion criteria are satisfied.
11. Perform reconciliation.
12. Mark historical ingestion complete.

## 13.3 Pagination workflow

```mermaid
flowchart TD

    A[Start historical ingestion]
    B[Load synchronization state]
    C[Request activity page]
    D{Request successful?}
    E[Apply recovery policy]
    F{Completion condition met?}
    G[Validate activity page]
    H[Store batch]
    I[Commit batch and checkpoint]
    J[Advance pagination]
    K[Reconcile imported activities]
    L[Complete ingestion]

    A --> B --> C --> D

    D -->|No| E
    E -->|Retry permitted| C
    E -->|Stop| M[Failed or interrupted]

    D -->|Yes| F
    F -->|No| G
    G --> H --> I --> J --> C

    F -->|Yes| K --> L
```

Completion conditions must follow verified API behavior.

A non-empty final page must always be processed before termination.

## 13.4 Pagination parameters

The following parameters have been observed in the initial request.

| Parameter | Observed value |
|---|---:|
| start | 0 |
| limit | 1 |

The following behavior remains unverified:

- Maximum supported page size.
- Offset advancement rules.
- Result ordering.
- Whether ordering remains stable across requests.
- Whether offset pagination is affected by newly created activities.
- Whether total activity count is available.

## 13.5 Batch size strategy

Batch sizes will be configurable.

The initial implementation should validate progressively larger
requests rather than assuming maximum supported values.

Illustrative API consumption for 3,000 activities:

| Activities per request | Theoretical data requests |
|---:|---:|
| 1 | 3,000 |
| 10 | 300 |
| 25 | 120 |
| 50 | 60 |
| 100 | 30 |
| 200 | 15 |

These figures exclude authentication, retries, completion checks and
reconciliation requests.

They do not establish supported Garmin API page sizes.

## 13.6 Historical checkpointing

Historical ingestion should persist:

- Dataset identifier.
- Synchronization mode.
- Current pagination position.
- Last successfully committed batch.
- Successfully processed record count.
- Execution start timestamp.
- Last successful progress timestamp.
- Execution status.

The checkpoint must advance only after the corresponding activity
records have been committed successfully.

## 13.7 Pagination consistency

Offset-based pagination may become inconsistent when records are added,
edited or removed during a historical import.

The ingestion pipeline should support:

- Overlapping retrieval where appropriate.
- Duplicate detection.
- Repeated-page detection.
- Stable source boundaries where supported.
- Final reconciliation.
- Resumption with a safety overlap.

An empty response alone does not prove historical completeness unless
pagination semantics have first been established.

---

# 14. Incremental synchronization

## 14.1 Objective

Incremental synchronization retrieves new or modified activity
information without repeating the entire historical import.

## 14.2 Synchronization strategy

The initial incremental strategy will use a configurable overlap with
the previously completed synchronization boundary.

The precise retrieval method depends on verified Garmin API filtering
and ordering capabilities.

Potential inputs include:

- Most recent successfully synchronized timestamp.
- Recent activity pages.
- Previously observed activity identifiers.
- Source modification timestamps where available.
- Configurable historical overlap.

## 14.3 Incremental workflow

```mermaid
flowchart TD

    A[Start incremental synchronization]
    B[Load previous successful state]
    C[Determine retrieval boundary]
    D[Retrieve recent activities]
    E[Validate and conditionally store]
    F{More relevant pages?}
    G[Advance retrieval position]
    H[Reconcile recent records]
    I[Save successful synchronization state]
    J[Complete]

    A --> B --> C --> D --> E --> F

    F -->|Yes| G --> D
    F -->|No| H --> I --> J
```

## 14.4 Late-arriving and modified activities

Activities may appear or change after their original recording date.

Examples include:

- Delayed device synchronization.
- Edited activity names.
- Manually uploaded activities.
- Corrected measurements.
- Reclassified activities.

Incremental synchronization must not rely exclusively on the highest
observed activity identifier.

A configurable overlap and periodic deeper reconciliation should be
used to reduce missed changes.

## 14.5 Deleted source activities

The initial implementation will not automatically delete local records
when an activity is missing from a subsequent API response.

Source deletion detection requires a separate reconciliation policy.

Absence from one response is not sufficient evidence of deletion.

## 14.6 Synchronization modes

| Mode | Purpose |
|---|---|
| Limited | Retrieve a specified number of activities |
| Historical | Retrieve available historical records |
| Incremental | Retrieve new and recently modified records |
| Resume | Continue an interrupted ingestion |
| Reconcile | Compare source and local records |
| Transform | Rebuild structured records from raw storage |
| Dry run | Validate processing without persistent writes |

---

# 15. API consumption and rate limiting

## 15.1 Objective

Minimize API consumption while respecting the authorized source
service's published usage policies.

## 15.2 Current observations

The initial successful test used:

- One authentication request.
- One activity retrieval request.

No rate-limit headers were reported.

The absence of rate-limit headers does not demonstrate that the API
has unlimited usage.

## 15.3 Consumption reduction principles

- Reuse valid authorization where supported.
- Retrieve activity summaries before detailed data.
- Prefer supported batch retrieval.
- Avoid downloading unchanged records unnecessarily.
- Perform transformations locally.
- Use raw storage for reprocessing.
- Avoid unnecessary authentication requests.
- Prevent concurrent duplicate synchronization runs.

## 15.4 Request pacing

The API client should support configurable:

- Request interval.
- Maximum requests per execution.
- Maximum retry attempts.
- Maximum cumulative retry duration.
- Per-request timeout.
- Overall execution timeout.

Values must be selected after reviewing supported API policies and
observed behavior.

## 15.5 Rate-limit handling

When the API returns a rate-limit response:

1. Stop submitting additional requests.
2. Record sanitized rate-limit metadata.
3. Respect server-provided retry instructions.
4. Preserve the last committed synchronization checkpoint.
5. Retry only within permitted policy and configured limits.
6. End the execution gracefully if continuation is inappropriate.

The application must not attempt to circumvent service usage limits.

## 15.6 Consumption metrics

Future operational reporting should include:

- Authentication requests.
- Data retrieval requests.
- Successful HTTP responses.
- Failed HTTP responses.
- Retry requests.
- Rate-limit responses.
- Total response bytes.
- Total request duration.
- Activities retrieved per request.

---

# 16. Error handling and recovery

## 16.1 Error classification

| Error category | Example | Intended action |
|---|---|---|
| Configuration | Missing environment setting | Stop execution |
| Authentication | Invalid credentials | Stop execution |
| Authorization | Access denied | Stop and report |
| Connectivity | Temporary network failure | Bounded retry |
| Timeout | Request timeout | Bounded retry |
| Rate limiting | HTTP 429 | Respect retry policy |
| Server failure | Temporary HTTP 5xx | Bounded retry |
| Client request | Invalid request parameters | Stop and correct |
| JSON decoding | Invalid response content | Reject response |
| Source validation | Missing activity identifier | Reject or isolate |
| Database connection | PostgreSQL unavailable | Stop or bounded retry |
| Database integrity | Constraint violation | Roll back affected transaction |
| Transformation | Unsupported source value | Preserve raw data and report |

## 16.2 Retry strategy

Retry behavior must be:

- Explicit.
- Bounded.
- Configurable.
- Restricted to suitable operations.
- Observable through sanitized logs.

Potential retryable conditions include temporary connectivity failures,
timeouts and selected transient server responses.

The application should use bounded exponential delay with jitter where
appropriate and respect server-provided retry instructions.

Authentication failures and permanent request errors must not be
retried indefinitely.

## 16.3 Recovery workflow

```mermaid
flowchart TD

    A[Pipeline error]
    B{Retryable condition?}
    C{Retry budget remaining?}
    D[Wait permitted delay]
    E[Retry operation]
    F[Rollback active transaction]
    G[Preserve committed checkpoint]
    H[Record sanitized failure]
    I[Stop or mark partial execution]

    A --> B
    B -->|Yes| C
    C -->|Yes| D --> E
    C -->|No| F
    B -->|No| F

    F --> G --> H --> I
```

## 16.4 Failure isolation

A single malformed activity should not permanently prevent historical
ingestion.

The initial implementation may use strict batch failure behavior for
simplicity.

A future implementation may isolate invalid records using a protected
quarantine mechanism.

Any skipped record must remain visible in operational reporting and
must not be silently considered successfully imported.

## 16.5 Execution exit codes

Proposed command-line exit codes:

| Code | Meaning |
|---:|---|
| 0 | Successful execution |
| 1 | Unexpected failure |
| 2 | Invalid configuration |
| 3 | Authentication or authorization failure |
| 4 | External API failure |
| 5 | Database failure |
| 6 | Data validation failure |
| 7 | Partial completion |
| 8 | Rate-limit interruption |

---

# 17. Transaction management

## 17.1 Transaction boundaries

The initial database ingestion strategy uses one transaction per
validated activity batch.

A complete historical import must not require one long-running
transaction.

## 17.2 Transaction workflow

```mermaid
flowchart TD

    A[Retrieve activity batch]
    B[Validate source data]
    C[Begin database transaction]
    D[Insert or update activities]
    E[Update batch checkpoint]
    F{All database operations successful?}
    G[Commit]
    H[Rollback]
    I[Report committed results]
    J[Report failure]

    A --> B --> C --> D --> E --> F

    F -->|Yes| G --> I
    F -->|No| H --> J
```

## 17.3 Transaction rules

- External API requests should occur outside database transactions.
- Database writes should use parameterized queries.
- Failed transactions must be rolled back.
- Committed batches must remain available after later failures.
- Checkpoint advancement must be atomic with associated batch writes
  when checkpointing is implemented.
- Database connections must be closed or returned to their pool.
- Execution statistics must reflect committed outcomes.

## 17.4 Raw and core transaction separation

Raw ingestion and structured transformation are logically separate
operations.

A transformation failure must not cause previously committed raw
source data to be lost.

This allows transformation errors to be corrected and reprocessed
without repeating external API requests.

## 17.5 Concurrent execution

The initial ingestion application should permit only one active
synchronization operation for the same account and dataset.

A future implementation may use:

- PostgreSQL advisory locks.
- A controlled execution lock.
- An operations table with concurrency controls.

Database primary keys remain the final duplicate prevention mechanism.

---

# 18. Operational monitoring and logging

## 18.1 Objectives

Operational monitoring should make it possible to determine:

- When ingestion occurred.
- Which dataset was processed.
- How many records were retrieved.
- How many records were inserted or updated.
- Whether execution completed successfully.
- Where an interrupted execution should resume.
- How many API requests were consumed.

## 18.2 Initial reporting

The initial application will produce a terminal execution summary.

Illustrative successful execution:

```text
==================================================
 GARMIN PULSE - ACTIVITY INGESTION
==================================================

Execution mode                 LIMITED
Configuration                  SUCCESSFUL
Database connection            SUCCESSFUL
Garmin authentication          SUCCESSFUL

Activities requested                    10
Activities retrieved                    10
Activities inserted                     10
Activities updated                       0
Activities unchanged                     0
Activities rejected                      0
Activities failed                        0

Database transaction             COMMITTED
Execution status                 SUCCESSFUL
==================================================
```

This is an example of the intended interface, not an actual
ingestion result.

## 18.3 Logging levels

| Level | Purpose |
|---|---|
| DEBUG | Sanitized technical diagnostics |
| INFO | Normal execution milestones |
| WARNING | Recoverable conditions |
| ERROR | Failed operation |
| CRITICAL | Execution cannot continue |

## 18.4 Proposed operational schema

The `ops` schema is planned for persistent execution monitoring.

```mermaid
erDiagram

    INGESTION_RUNS ||--o{ INGESTION_BATCHES : contains
    INGESTION_RUNS ||--o{ API_REQUESTS : performs
    INGESTION_RUNS ||--o{ INGESTION_ERRORS : records
    INGESTION_RUNS ||--o{ INGESTION_STATE : updates

    INGESTION_RUNS {
        uuid run_id PK
        text dataset
        text execution_mode
        text status
        timestamptz started_at
        timestamptz completed_at
    }

    INGESTION_BATCHES {
        bigint batch_id PK
        uuid run_id FK
        int batch_number
        int records_received
        int records_inserted
        int records_updated
        int records_unchanged
    }

    API_REQUESTS {
        bigint request_id PK
        uuid run_id FK
        text endpoint_category
        int http_status
        int response_bytes
        float duration_seconds
    }

    INGESTION_ERRORS {
        bigint error_id PK
        uuid run_id FK
        text error_category
        text sanitized_message
        timestamptz occurred_at
    }

    INGESTION_STATE {
        text dataset PK
        uuid run_id FK
        jsonb checkpoint
        timestamptz updated_at
    }
```

This is a conceptual model and does not represent existing database
tables.

## 18.5 Proposed operational tables

| Table | Purpose |
|---|---|
| ops.ingestion_runs | Overall execution history |
| ops.ingestion_batches | Batch-level processing statistics |
| ops.ingestion_state | Resumable synchronization state |
| ops.api_requests | Sanitized request consumption metrics |
| ops.ingestion_errors | Sanitized error reporting |

## 18.6 Execution lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING

    PENDING --> RUNNING

    RUNNING --> SUCCESSFUL
    RUNNING --> PARTIAL
    RUNNING --> FAILED
    RUNNING --> INTERRUPTED

    INTERRUPTED --> RUNNING
    PARTIAL --> RUNNING

    SUCCESSFUL --> [*]
    FAILED --> [*]
```

## 18.7 Operational metrics

Future monitoring may calculate:

- Successful synchronization rate.
- Average ingestion duration.
- API requests per imported activity.
- Data freshness.
- Last successful synchronization.
- Records processed per second.
- Percentage of unchanged records.
- Validation failure rate.
- Retry frequency.
- Database growth.

---

# 19. Security and privacy

## 19.1 Security objectives

Garmin Pulse processes sensitive personal fitness, location and
physiological information.

The ingestion architecture must protect:

- Garmin API credentials.
- Access tokens.
- Database passwords.
- Personal activity information.
- Health measurements.
- GPS coordinates.
- Personal profile information.
- Database backups.

## 19.2 Database role separation

| Role | Responsibility |
|---|---|
| garmin_admin | Administrative operations |
| garmin_migrator | Database structure changes |
| garmin_app | Routine application data operations |
| garmin_readonly | Authorized analytical access |

Routine ingestion must use `garmin_app`.

Administrative and migration credentials must not be required by
normal ingestion execution.

## 19.3 Sensitive source attributes

The observed activity source contains personal attributes including:

- `ownerDisplayName`
- `ownerFullName`
- `ownerId`
- `ownerProfileImageUrlLarge`
- `ownerProfileImageUrlMedium`
- `ownerProfileImageUrlSmall`
- `startLatitude`
- `startLongitude`
- `endLatitude`
- `endLongitude`
- `locationName`

These attributes must not be included in routine terminal output or
application logs.

## 19.4 Secret management

- Store local secrets outside version-controlled files.
- Exclude `.env` from Git.
- Maintain restrictive permissions on private configuration files.
- Use placeholders in `.env.example`.
- Do not print database connection strings containing credentials.
- Do not log HTTP authorization headers.
- Do not commit authentication responses.
- Do not embed credentials in test fixtures.
- Avoid persisting access tokens unless explicitly required.

## 19.5 Data minimization

Complete source objects are preserved in the restricted raw layer
subject to the project's retention and privacy policy.

Only necessary attributes should be propagated into analytical layers.

Personally identifying attributes should be excluded from machine
learning feature datasets unless explicitly justified.

## 19.6 Backup protection

Database backup procedures should:

- Protect backups against unauthorized access.
- Use encryption where appropriate.
- Define a retention policy.
- Keep backups outside the Git repository.
- Include periodic restoration verification.
- Protect raw data with equivalent controls to the live database.

## 19.7 Logging restrictions

The following must never appear in ordinary application logs:

- API keys.
- Access tokens.
- Database passwords.
- Complete private configuration.
- HTTP authorization headers.
- Authentication response bodies.
- Complete personal source payloads.
- Raw GPS coordinates.
- Personal profile information.

Error messages must be sanitized before being written to operational
logs or monitoring tables.

---

# 20. Data quality and validation

## 20.1 Validation layers

```mermaid
flowchart TD

    A[HTTP response]
    B[Transport validation]
    C[JSON decoding]
    D[Response structure validation]
    E[Activity identifier validation]
    F[Database constraints]
    G[Transformation validation]
    H[Analytical quality checks]

    A --> B --> C --> D --> E --> F --> G --> H
```

## 20.2 Raw ingestion validation

Each accepted source activity must:

- Be a JSON object.
- Contain an `activityId`.
- Have an integral identifier compatible with PostgreSQL BIGINT.
- Match the identifier used for database persistence.
- Be representable as valid PostgreSQL JSONB.

The application should reject Boolean and fractional identifiers even
when language-level numeric coercion might otherwise accept them.

Missing optional activity measurements should not prevent raw storage.

## 20.3 Structured validation

Core transformation should check:

- Valid activity type.
- Valid activity date.
- Supported timestamp representation.
- Correct measurement units.
- Numeric type compatibility.
- Non-negative distance where applicable.
- Non-negative duration where applicable.
- Consistency of related measurement values.

Unusual physiological measurements should be flagged for review rather
than silently modified or discarded.

## 20.4 Data quality dimensions

| Dimension | Purpose |
|---|---|
| Completeness | Required source information is available |
| Uniqueness | Duplicate activities are prevented |
| Validity | Values match expected formats |
| Consistency | Related measurements are coherent |
| Accuracy | Transformations preserve verified meaning |
| Timeliness | Recent activities become available promptly |
| Traceability | Structured records can be associated with sources |

## 20.5 Reconciliation

Reconciliation should compare:

- Retrieved records against committed records.
- Raw activity identifiers against core activity identifiers.
- Source page overlap against duplicate outcomes.
- Expected historical boundaries against imported activity dates.
- Pending transformations against completed transformations.

A simple equality of raw and core record counts is not sufficient to
demonstrate complete and correct transformation.

## 20.6 Example quality queries

Current raw record count:

```sql
SELECT COUNT(*) AS raw_activity_count
FROM raw.activity_summaries;
```

Current core record count:

```sql
SELECT COUNT(*) AS core_activity_count
FROM core.activities;
```

Source attribute coverage:

```sql
SELECT
    COUNT(*) AS total_activities,
    COUNT(*) FILTER (
        WHERE source_payload ? 'averageHR'
    ) AS with_average_hr,
    COUNT(*) FILTER (
        WHERE source_payload ? 'activityTrainingLoad'
    ) AS with_training_load
FROM raw.activity_summaries;
```

Activity type distribution:

```sql
SELECT
    source_payload
        -> 'activityType'
        ->> 'typeKey' AS activity_type,
    COUNT(*) AS activity_count
FROM raw.activity_summaries
GROUP BY 1
ORDER BY 2 DESC;
```

Attribute presence does not necessarily mean that the corresponding
measurement is non-null or valid.

---

# 21. Automation and scheduling

## 21.1 Initial execution model

The first implementation uses manual command-line execution.

This allows:

- Controlled API consumption.
- Direct verification of results.
- Gradual validation of historical ingestion.
- Simplified troubleshooting.
- Safe development of duplicate prevention.

## 21.2 Future automation

Once ingestion is reliable, automated execution may be introduced.

Potential scheduling mechanisms include:

- macOS launchd.
- A dedicated operating system scheduler.
- A scheduled container.
- Application-triggered synchronization.

The scheduler will invoke the same ingestion services used by the
command-line application.

Business logic must not be duplicated in scheduling scripts.

## 21.3 Proposed automation workflow

```mermaid
flowchart TD

    A[Scheduler or manual trigger]
    B{Existing synchronization running?}
    C[Skip or defer execution]
    D[Acquire execution lock]
    E[Run incremental ingestion]
    F[Transform pending raw records]
    G[Refresh analytical metrics]
    H[Record execution outcome]
    I[Release execution lock]

    A --> B
    B -->|Yes| C
    B -->|No| D

    D --> E --> F --> G --> H --> I
```

Failure paths must also release execution locks safely.

## 21.4 Scheduling policy

Synchronization frequency must be selected according to:

- Garmin API usage policies.
- User requirements.
- Device synchronization behavior.
- Historical import completion.
- Data freshness requirements.
- Local workstation availability.

No automated synchronization interval has been selected in the
initial architecture.

---

# 22. Testing strategy

## 22.1 Testing levels

| Test type | Purpose |
|---|---|
| Unit tests | Validate individual Python functions |
| Configuration tests | Verify configuration behavior |
| API client tests | Validate mocked HTTP responses |
| Database integration tests | Validate PostgreSQL persistence |
| Transformation tests | Verify standardized measurements |
| Pipeline tests | Validate end-to-end coordination |
| Recovery tests | Validate interrupted execution |
| Security tests | Verify application secret redaction |
| Regression tests | Preserve existing behavior |

## 22.2 Target test structure

```text
tests/
|
+-- core/
|   +-- test_config.py
|   +-- test_logging.py
|
+-- garmin/
|   +-- test_authentication.py
|   +-- test_client.py
|   +-- test_rate_limiter.py
|
+-- db/
|   +-- test_connection.py
|   +-- test_activities_repository.py
|
+-- ingestion/
|   +-- test_activities.py
|   +-- test_historical.py
|   +-- test_incremental.py
|   +-- test_validation.py
|
+-- transformations/
|   +-- test_activities.py
|
+-- fixtures/
    +-- synthetic_activity.json
    +-- synthetic_activity_page.json
```

## 22.3 Test data strategy

Automated tests should use synthetic or appropriately sanitized
activity objects.

Real personal activity payloads must not be committed to the source
repository.

Routine automated tests must not require Garmin API access.

Live API tests must be explicitly enabled and remain limited in scope.

Database integration tests should use an isolated test database or
controlled rollback strategy.

## 22.4 Required persistence tests

| Test | Expected result |
|---|---|
| Insert new activity | One new row |
| Insert unchanged activity again | No duplicate |
| Update existing activity | Existing row modified |
| Preserve first ingestion timestamp | Original timestamp retained |
| Preserve unchanged update timestamp | No unnecessary timestamp change |
| Invalid identifier | Rejected |
| Missing source identifier | Rejected |
| Identifier mismatch | Rejected |
| Additional source attribute | Preserved |
| Missing optional attribute | Accepted |
| Invalid JSON structure | Rejected |
| Transaction failure | No partial batch commit |
| Interrupted historical ingestion | Resume from safe checkpoint |

## 22.5 Initial end-to-end validation

The first successful ingestion test must demonstrate:

1. Successful configuration loading.
2. PostgreSQL connection using `garmin_app`.
3. Successful Garmin authentication.
4. Retrieval of one real activity.
5. Successful source validation.
6. Successful insertion into `raw.activity_summaries`.
7. Successful database commit.
8. Independent verification of the stored record.
9. Repeated ingestion of the same unchanged activity.
10. Confirmation that no duplicate was created.

---

# 23. Future data sources

## 23.1 Expansion strategy

Activity ingestion establishes a reusable architecture for future
datasets.

Each additional dataset should introduce:

- A source capability assessment.
- A documented source contract.
- A dedicated retrieval method.
- Dataset-specific validation.
- A raw storage definition.
- A structured transformation.
- A synchronization strategy.
- Data quality checks.
- Automated tests.

## 23.2 Potential datasets

| Dataset | Potential analytical purpose |
|---|---|
| Activities | Training history and performance |
| Activity laps | Split and pacing analysis |
| Activity samples | Detailed physiological response |
| GPS tracks | Route and terrain analysis |
| Daily summaries | Lifestyle patterns |
| Sleep | Recovery trends |
| HRV | Physiological variability trends |
| Resting heart rate | Longitudinal physiological trends |
| Stress | Daily stress relationships |
| Body Battery | Energy and recovery relationships |
| Body composition | Long-term body measurement trends |
| Training readiness | Training context |
| Training status | Long-term training context |
| VO2 max | Fitness estimate trends |

Availability through the configured Garmin Personal API has not been
verified for all listed datasets.

## 23.3 Detailed activity files

Original activity files may eventually provide additional time-series
measurements.

Possible contents include:

- Heart rate samples.
- GPS positions.
- Speed samples.
- Cadence.
- Power.
- Elevation.
- Temperature.
- Lap information.

If these files become available, a dedicated architecture decision
will determine whether binary content should be stored in PostgreSQL
or in protected local file storage with database metadata.

## 23.4 Time-series storage

Detailed sensor data may have substantially different storage and
query requirements from activity summaries.

Before introducing time-series-specific infrastructure, the project
should measure:

- Sample frequency.
- Historical activity duration.
- Estimated record counts.
- Database growth.
- Query performance.
- Index size.
- Retention requirements.

Standard PostgreSQL remains the initial database platform.

---

# 24. Analytics and machine learning

## 24.1 Data preparation pipeline

```mermaid
flowchart TD

    A[(Raw Garmin Data)]
    B[Validation and normalization]
    C[(Core Activity Data)]
    D[Daily aggregation]
    E[Weekly aggregation]
    F[Training metrics]
    G[Recovery indicators]
    H[Feature engineering]
    I[(ML Feature Datasets)]
    J[Model Training]
    K[Model Evaluation]
    L[Predictions]
    M[Dashboards and Insights]

    A --> B --> C

    C --> D
    C --> E
    C --> F
    C --> G

    D --> H
    E --> H
    F --> H
    G --> H

    H --> I --> J --> K --> L
    L --> M
    D --> M
    E --> M
    F --> M
```

## 24.2 Potential activity features

Potential future measurements include:

- Daily activity duration.
- Weekly running distance.
- Rolling training volume.
- Training frequency.
- Average activity pace.
- Pace variability.
- Heart rate distribution.
- Heart rate zone distribution.
- Elevation-adjusted performance indicators.
- Training load accumulation.
- Aerobic training effect trends.
- Anaerobic training effect trends.
- Rest-day frequency.
- Performance consistency.

## 24.3 Potential combined features

Once additional datasets are available:

- Sleep duration versus subsequent performance.
- HRV trends versus training load.
- Resting heart rate versus activity intensity.
- Body Battery change versus exercise duration.
- Stress indicators versus recovery.
- Training intensity versus subsequent performance.

These relationships are analytical hypotheses.

Observed associations must not automatically be interpreted as causal
relationships or medical conclusions.

## 24.4 Machine learning data requirements

Machine learning datasets should support:

- Reproducible feature generation.
- Explicit feature definitions.
- Transformation version tracking.
- Time-aware train and test separation.
- Missing-data handling.
- Prevention of future-information leakage.
- Consistent unit definitions.
- Source lineage.
- Model evaluation against appropriate baselines.

Features used for prediction must only contain information available
at the time the prediction would have been made.

## 24.5 Separation of analytical responsibilities

| Layer | Responsibility |
|---|---|
| raw | Preserve source measurements |
| core | Standardize domain measurements |
| analytics | Calculate interpretable metrics |
| ml | Prepare features and store model outputs |

Machine learning predictions must never overwrite original source
measurements.

---

# 25. Implementation roadmap

## 25.1 Phase 1 — Development environment

Status: Completed

- Local project repository.
- Python development environment.
- Initial package structure.
- Environment configuration.

## 25.2 Phase 2 — PostgreSQL infrastructure

Status: Completed

- Podman PostgreSQL environment.
- Database initialization.
- Database connectivity.

## 25.3 Phase 3 — Database roles and schemas

Status: Completed

- Administrative role.
- Migration role.
- Application role.
- Read-only role.
- Raw schema.
- Core schema.
- Analytics schema.
- ML schema.

## 25.4 Phase 4 — Initial activity model

Status: Completed

- Core activities table.
- Activity primary key.
- Activity date index.
- Initial structured measurements.

## 25.5 Phase 5 — Garmin API validation

Status: Completed experimentally

- Personal API configuration.
- Authentication validation.
- Access token acquisition.
- First activity retrieval.
- JSON structure inspection.
- Initial field inventory.

## 25.6 Phase 6 — Raw storage infrastructure

Status: Completed

- Existing database inspection.
- Raw activity summary design.
- JSONB storage implementation.
- Identifier validation.
- Primary key implementation.
- Role-based application privileges.
- Live database verification.
- Initial data ingestion architecture documentation.

## 25.7 Phase 7 — Permanent application configuration

Status: Next

- Inspect existing Python dependencies.
- Confirm environment variable names.
- Implement configuration loading.
- Implement startup validation.
- Implement secret-safe configuration behavior.
- Introduce configuration tests.

## 25.8 Phase 8 — Permanent Garmin API client

Status: Planned

- Authentication module.
- Reusable HTTP client.
- Request timeout handling.
- Response validation.
- Sanitized exception handling.
- Activity summary retrieval.

## 25.9 Phase 9 — PostgreSQL application connection

Status: Planned

- Confirm selected PostgreSQL driver.
- Implement database connection module.
- Connect using `garmin_app`.
- Verify application privileges.
- Implement transaction handling.

## 25.10 Phase 10 — First permanent ingestion

Status: Planned

- Implement activity repository.
- Implement source validation.
- Implement command-line ingestion.
- Retrieve one activity.
- Persist one raw activity.
- Verify committed record.

## 25.11 Phase 11 — Idempotency validation

Status: Planned

- Repeated activity insertion.
- Conditional update validation.
- Unchanged activity detection.
- Timestamp preservation.
- Transaction rollback testing.

## 25.12 Phase 12 — Historical ingestion

Status: Planned

- Confirm pagination behavior.
- Confirm API usage limitations.
- Implement configurable batches.
- Implement operational monitoring.
- Implement checkpointing.
- Execute controlled historical ingestion.
- Perform historical reconciliation.

## 25.13 Phase 13 — Raw-to-core transformation

Status: Planned

- Confirm measurement units.
- Confirm timestamp semantics.
- Implement deterministic mapping.
- Extend core activity measurements where required.
- Transform historical raw activities.
- Validate structured data quality.

## 25.14 Phase 14 — Incremental synchronization

Status: Planned

- Synchronization boundaries.
- Overlap strategy.
- Modified activity detection.
- Late-arriving activity handling.
- Periodic reconciliation.

## 25.15 Phase 15 — Automation and monitoring

Status: Proposed

- Scheduled synchronization.
- Execution history.
- Data freshness monitoring.
- Operational alerts.
- Recovery procedures.

## 25.16 Phase 16 — Additional Garmin datasets

Status: Proposed

- Source capability verification.
- Additional raw datasets.
- Additional structured models.
- Dataset-specific synchronization.

## 25.17 Phase 17 — Analytics and AI

Status: Proposed

- Exploratory data analysis.
- Analytical dashboards.
- Feature engineering.
- Machine learning experiments.
- Model evaluation.
- Personal fitness insights.

---

# 26. Architecture decision records

## ADR-ING-001 — API-first ingestion

Status: Accepted

Decision:

Use the authorized Garmin Personal API as the initial external data
source.

Rationale:

Provides a structured integration mechanism and reduces dependence on
manual data exports.

Consequences:

The application depends on API availability, supported datasets and
published usage policies.

## ADR-ING-002 — ELT architecture

Status: Accepted

Decision:

Load original logical source objects before analytical transformation.

Rationale:

Enables local reprocessing and protects against early loss of useful
attributes.

Consequences:

Raw and structured storage require separately managed processing
stages.

## ADR-ING-003 — PostgreSQL JSONB raw storage

Status: Accepted and implemented

Decision:

Store Garmin activity summaries as JSONB objects.

Rationale:

Supports variable source attributes and nested data without requiring
immediate relational schema changes.

Consequences:

Source formatting is not preserved byte-for-byte and selected
attributes require explicit transformation.

## ADR-ING-004 — Garmin activity identifier

Status: Accepted and implemented

Decision:

Use the Garmin activity identifier as the raw table primary key for
the single-account architecture.

Rationale:

Provides deterministic identity and database-enforced duplicate
prevention.

Consequences:

A future multi-account implementation must reconsider identifier scope.

## ADR-ING-005 — Conditional UPSERT

Status: Accepted design, implementation pending

Decision:

Update stored activity summaries only when the logical source JSON
content changes.

Rationale:

Avoid duplicate rows and unnecessary writes.

Consequences:

The application must provide reliable insert, update and unchanged
outcome accounting.

## ADR-ING-006 — Batch transaction boundaries

Status: Accepted design, implementation pending

Decision:

Use one database transaction per validated ingestion batch.

Rationale:

Limits rollback scope and supports recoverable historical imports.

Consequences:

A historical execution may complete partially and requires explicit
checkpoint management.

## ADR-ING-007 — Dedicated application role

Status: Accepted and partially implemented

Decision:

Use `garmin_app` for routine application ingestion.

Rationale:

Protect database structure and administrative capabilities from
ordinary application operations.

Consequences:

Required privileges must be explicitly verified when new tables are
introduced.

## ADR-ING-008 — Local-first deployment

Status: Accepted

Decision:

Operate the initial application and database locally.

Rationale:

Simplifies development and maintains local control of sensitive
personal information.

Consequences:

Availability and scheduled execution depend on the local workstation.

## ADR-ING-009 — Manual execution before automation

Status: Accepted

Decision:

Validate ingestion manually before enabling scheduled synchronization.

Rationale:

Prevents uncontrolled API consumption and simplifies troubleshooting.

Consequences:

Synchronization remains user-initiated during initial development.

## ADR-ING-010 — Summary-first ingestion

Status: Accepted

Decision:

Retrieve activity summaries before attempting detailed activity or
sensor file ingestion.

Rationale:

Provides useful historical data with fewer source requests and lower
initial storage complexity.

Consequences:

Some advanced analyses will require additional retrieval capabilities.

## ADR-ING-011 — Latest source representation

Status: Accepted and implemented

Decision:

Retain the latest successfully retrieved activity summary per
identifier in the initial raw table.

Rationale:

Simplifies repeatable synchronization and limits unnecessary history.

Consequences:

Previous source versions are not retained when an activity is updated.

A separate revision history mechanism may be introduced later.

## ADR-ING-012 — Operational schema

Status: Planned

Decision:

Separate future ingestion monitoring and synchronization metadata
from personal activity and analytical data using an `ops` schema.

Rationale:

Improves operational visibility and separates application state from
business data.

Consequences:

Additional database migrations and privilege configuration will be
required before resumable historical ingestion is implemented.

---

# 27. Acceptance criteria

## 27.1 Initial ingestion acceptance criteria

The first permanent ingestion milestone is complete when:

- [ ] Configuration is loaded from the existing environment.
- [ ] Required settings are validated.
- [ ] Sensitive configuration is not printed.
- [ ] The Python application connects using `garmin_app`.
- [ ] Garmin authentication succeeds.
- [ ] One real activity is retrieved.
- [ ] The source response is validated.
- [ ] The full logical activity object is persisted as JSONB.
- [ ] The transaction commits successfully.
- [ ] The stored activity identifier matches the source.
- [ ] Repeating ingestion does not create a duplicate.
- [ ] Unchanged activity timestamps remain unchanged.
- [ ] Application output provides accurate processing statistics.
- [ ] No private activity values appear in routine logs.
- [ ] Automated tests cover the initial ingestion behavior.

## 27.2 Historical ingestion acceptance criteria

- [ ] Pagination behavior is verified.
- [ ] Maximum supported request sizes are established.
- [ ] API usage policies are respected.
- [ ] Historical data is retrieved in controlled batches.
- [ ] Successful batches are committed independently.
- [ ] Synchronization checkpoints are persisted.
- [ ] Interrupted ingestion can resume safely.
- [ ] Duplicate records are prevented.
- [ ] Invalid activities are reported.
- [ ] Repeated pages are detected.
- [ ] Historical completeness is reconciled against available evidence.
- [ ] API consumption is measurable.

## 27.3 Structured transformation acceptance criteria

- [ ] Source measurement units are verified.
- [ ] Source timestamp semantics are verified.
- [ ] Core activity identifiers are generated deterministically.
- [ ] Required core measurements are correctly mapped.
- [ ] Missing measurements remain distinguishable from zero.
- [ ] Transformations can run without Garmin API access.
- [ ] Transformation failures do not destroy raw data.
- [ ] Repeated transformations produce consistent results.
- [ ] Raw-to-core reconciliation is available.

## 27.4 Incremental synchronization acceptance criteria

- [ ] New activities are detected.
- [ ] Recently modified activities are updated.
- [ ] Unchanged activities are not unnecessarily rewritten.
- [ ] Late-arriving activities are handled.
- [ ] Synchronization state advances only after successful persistence.
- [ ] Failed executions preserve previously committed progress.
- [ ] Concurrent synchronization runs are controlled.
- [ ] Execution history is available.
- [ ] Reconciliation procedures are documented.

---

# Appendix A — Current physical database inventory

The following database objects have been verified during the initial
implementation.

```text
garmin_pulse
|
+-- raw
|   +-- activity_summaries
|       +-- garmin_activity_id  BIGINT
|       +-- source_payload      JSONB
|       +-- first_ingested_at   TIMESTAMPTZ
|       +-- last_updated_at     TIMESTAMPTZ
|
+-- core
|   +-- activities
|       +-- activity_key        TEXT
|       +-- activity_date       DATE
|       +-- activity_type       TEXT
|       +-- distance_km         DOUBLE PRECISION
|       +-- duration_minutes    DOUBLE PRECISION
|       +-- avg_heart_rate      DOUBLE PRECISION
|       +-- max_heart_rate      DOUBLE PRECISION
|       +-- calories            DOUBLE PRECISION
|       +-- elevation_gain_m    DOUBLE PRECISION
|       +-- imported_at         TIMESTAMPTZ
|
+-- analytics
|
+-- ml
```

# Appendix B — Open technical questions

The following questions must be resolved through documentation review
and controlled validation during implementation.

| ID | Question |
|---|---|
| ING-Q01 | What is the maximum supported activity page size? |
| ING-Q02 | What ordering guarantees exist for activity retrieval? |
| ING-Q03 | What are the supported request quotas? |
| ING-Q04 | What is the documented access token lifetime? |
| ING-Q05 | What is the supported token renewal mechanism? |
| ING-Q06 | Are date-based activity filters supported? |
| ING-Q07 | Are source modification timestamps available? |
| ING-Q08 | What measurement units are used for distance and duration? |
| ING-Q09 | What units are used for speed and stride length? |
| ING-Q10 | What precise timestamp and timezone semantics apply? |
| ING-Q11 | Are detailed activity endpoints available? |
| ING-Q12 | Are original activity files available? |
| ING-Q13 | Which additional wellness datasets are accessible? |
| ING-Q14 | What is the historical data availability boundary? |
| ING-Q15 | Which PostgreSQL Python driver is already installed? |
| ING-Q16 | What environment variable names already exist? |
| ING-Q17 | What is the preferred backup and recovery policy? |
| ING-Q18 | How should source deletions be reconciled? |
| ING-Q19 | Is source version history required? |
| ING-Q20 | What synchronization frequency is appropriate? |

# Appendix C — Glossary

| Term | Definition |
|---|---|
| API | Application Programming Interface |
| ELT | Extract, Load, Transform |
| JSON | JavaScript Object Notation |
| JSONB | PostgreSQL binary JSON representation |
| UPSERT | Insert a record or update an existing conflicting record |
| Idempotency | Repeated processing does not introduce unintended changes |
| Backfill | Import of historical source data |
| Incremental synchronization | Retrieval of new or modified records |
| Checkpoint | Persisted synchronization progress |
| Reconciliation | Comparison of source and stored data |
| Batch | Group of records processed together |
| Data lineage | Traceability between source and derived data |
| Raw layer | Original logical source data |
| Core layer | Standardized structured data |
| HRV | Heart Rate Variability |
| ML | Machine Learning |
| CLI | Command-Line Interface |
| ADR | Architecture Decision Record |

# Appendix D — Document revision history

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-29 | Initial ingestion architecture following successful Garmin API validation and raw PostgreSQL storage implementation |

---

End of Garmin Pulse Data Ingestion Architecture.
