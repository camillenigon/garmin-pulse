# Garmin Pulse — Database Architecture

| Document property | Value |
|---|---|
| Project | Garmin Pulse |
| Document | Database Architecture |
| Version | 1.0 |
| Last updated | 2026-12-29 |
| Status | Initial database foundation implemented |
| Database engine | PostgreSQL 18 |
| Environment | Local development |

---

## Table of contents

1. [Purpose and scope](#1-purpose-and-scope)
2. [Architecture overview](#2-architecture-overview)
3. [Technology stack](#3-technology-stack)
4. [Physical architecture](#4-physical-architecture)
5. [Logical database architecture](#5-logical-database-architecture)
6. [Schema responsibilities](#6-schema-responsibilities)
7. [Database roles](#7-database-roles)
8. [Authentication and security](#8-authentication-and-security)
9. [Authorization and privileges](#9-authorization-and-privileges)
10. [Search paths](#10-search-paths)
11. [Initial data model](#11-initial-data-model)
12. [Data lifecycle](#12-data-lifecycle)
13. [Configuration management](#13-configuration-management)
14. [Infrastructure files](#14-infrastructure-files)
15. [Architecture decisions](#15-architecture-decisions)
16. [Implementation status](#16-implementation-status)
17. [Future developments](#17-future-developments)

---

## 1. Purpose and scope

Garmin Pulse is a personal data engineering, analytics and
artificial intelligence project built around historical Garmin
health and activity data.

PostgreSQL serves as the central persistent data repository.

The database architecture is designed to support:

- Historical Garmin activity storage.
- Automated data ingestion.
- Data cleaning and normalization.
- Statistical analysis.
- Interactive data exploration.
- Feature engineering.
- Machine learning experiments.
- Predictive analytics.
- Future generative AI applications.

The database is intended to separate data acquisition,
data preparation, analytical processing and machine learning
workloads.

This document describes the implemented database foundation
and the intended evolution of the architecture.

It does not claim that all planned components are operational.

---

## 2. Architecture overview

The database occupies a central position between the data
acquisition and artificial intelligence layers.

```mermaid
flowchart TD
    A[Garmin Connect]
    B[Python Data Ingestion]
    C[Validation and Transformation]
    D[(PostgreSQL)]
    E[Pandas and NumPy]
    F[JupyterLab]
    G[Statistical Analysis]
    H[Feature Engineering]
    I[Machine Learning]
    J[AI Applications]
    K[Interactive Dashboards]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    I --> K
    I -.->|Persist predictions| D

    style D fill:#238636,color:#ffffff
    style B fill:#2563eb,color:#ffffff
    style C fill:#2563eb,color:#ffffff
    style H fill:#7c3aed,color:#ffffff
    style I fill:#7c3aed,color:#ffffff
    style J fill:#db2777,color:#ffffff
```

This diagram represents the target platform architecture.

The initial PostgreSQL foundation has been implemented.
Data ingestion, analytics and AI components are subsequent
development phases.

### Design principles

- Centralized and persistent data storage.
- Separation of responsibilities.
- Least-privilege database access.
- Reproducible infrastructure configuration.
- Separation of credentials from source code.
- Preservation of original source data.
- Reusable analytical datasets.
- Incremental implementation driven by actual requirements.

---

## 3. Technology stack

| Component | Technology | Status |
|---|---|---|
| Host operating system | macOS | Implemented |
| Container engine | Podman | Implemented |
| Container orchestration | Compose | Implemented |
| Database engine | PostgreSQL 18 | Implemented |
| Database administration | psql | Implemented |
| Persistent storage | Podman named volume | Implemented |
| Infrastructure configuration | YAML and SQL | Implemented |
| Local secret management | Environment file | Implemented |
| Version control | Git | Implemented |
| Database connectivity | Psycopg | Selected |
| Database abstraction | SQLAlchemy | Planned |
| Database migrations | Alembic | Deferred |
| Data manipulation | Pandas and NumPy | Planned |
| Interactive analysis | JupyterLab | Planned |
| Machine learning | Scikit-learn | Planned |

The last inspected PostgreSQL server version was 18.7.

---

## 4. Physical architecture

PostgreSQL runs inside a container managed by Podman.

On macOS, the container runs inside the Podman Linux
virtual machine.

```mermaid
flowchart TD
    subgraph HOST[macOS]
        A[Garmin Pulse Project]
        B[Python Applications]
        C[JupyterLab]
        D[127.0.0.1:5432]
    end

    subgraph VM[Podman Linux Virtual Machine]
        subgraph NETWORK[garmin-pulse-network]
            E[PostgreSQL Container]
            F[(garmin_pulse)]
        end

        G[(Persistent Named Volume)]
    end

    A -->|Compose configuration| E
    B --> D
    C --> D
    D -->|Port forwarding| E
    E --> F
    F <--> G

    style E fill:#2563eb,color:#ffffff
    style F fill:#238636,color:#ffffff
    style G fill:#7c3aed,color:#ffffff
```

### Infrastructure configuration

| Property | Value |
|---|---|
| Container name | garmin-pulse-postgres |
| Container image | docker.io/library/postgres:18 |
| Database name | garmin_pulse |
| Host address | 127.0.0.1 |
| Host port | 5432 by default |
| Container port | 5432 |
| Network | garmin-pulse-network |
| Network driver | bridge |
| Persistent volume | garmin-pulse-postgres-data |
| Volume mount | /var/lib/postgresql |
| Restart policy | unless-stopped |
| Health check | pg_isready |

### Network exposure

The PostgreSQL port is published exclusively on the macOS
loopback interface.

```yaml
ports:
  - "127.0.0.1:${POSTGRES_PORT:-5432}:5432"
```

This limits direct access through the published host port
to the local machine.

Other containers with suitable network connectivity may
still reach PostgreSQL through its container network.

### Persistent storage

Database files are stored in a named Podman volume.

```yaml
volumes:
  - postgres_data:/var/lib/postgresql
```

The database storage lifecycle is independent of the
PostgreSQL container lifecycle.

Container recreation can preserve database contents provided
that the existing named volume is retained.

The persistent volume is not a substitute for a database
backup.

Deleting the volume can permanently remove the database.

---

## 5. Logical database architecture

Garmin Pulse uses a single PostgreSQL database containing
four dedicated project schemas.

```mermaid
flowchart TD
    A[(garmin_pulse)]

    A --> B[raw]
    A --> C[core]
    A --> D[analytics]
    A --> E[ml]

    B --> B1[Original source records]
    C --> C1[activities]
    D --> D1[Aggregated metrics]
    E --> E1[Features and predictions]

    style A fill:#238636,color:#ffffff
    style B fill:#64748b,color:#ffffff
    style C fill:#2563eb,color:#ffffff
    style D fill:#7c3aed,color:#ffffff
    style E fill:#db2777,color:#ffffff
    style C1 fill:#238636,color:#ffffff
```

### Schema inventory

| Schema | Owner | Responsibility |
|---|---|---|
| raw | garmin_migrator | Original source data |
| core | garmin_migrator | Structured and normalized data |
| analytics | garmin_migrator | Analytical datasets |
| ml | garmin_migrator | Machine learning datasets |
| public | pg_database_owner | PostgreSQL default schema |

All four project schemas have been created and verified.

The public schema is retained but is not intended for
Garmin Pulse application objects.

At the initial inventory, only core.activities exists
as a project table.

---

## 6. Schema responsibilities

### 6.1 Raw schema

The raw schema is intended to preserve source records
before transformation.

Its purpose is to support:

- Original data preservation.
- Data ingestion auditing.
- Reprocessing.
- Troubleshooting.
- Future changes to transformation logic.

Potential future tables:

- raw.garmin_activities
- raw.garmin_sleep
- raw.garmin_daily_metrics

Original JSON responses may be stored using PostgreSQL
JSONB where appropriate.

Status: schema implemented, tables pending.

### 6.2 Core schema

The core schema contains validated and structured data.

Its purpose is to provide:

- Consistent data types.
- Standardized measurement units.
- Duplicate prevention.
- Stable business identifiers.
- Reusable structured datasets.

Implemented table:

- core.activities

Potential future tables:

- core.activity_laps
- core.heart_rate
- core.sleep
- core.daily_metrics

Status: schema and initial activity table implemented.

### 6.3 Analytics schema

The analytics schema is intended to contain reusable
aggregations and statistical datasets.

Potential future objects:

- analytics.weekly_training_summary
- analytics.monthly_training_volume
- analytics.performance_trends
- analytics.heart_rate_statistics
- analytics.running_efficiency

These objects may be implemented as views, materialized
views or tables depending on analytical requirements.

Status: schema implemented, analytical objects pending.

### 6.4 Machine learning schema

The ml schema is intended to support machine learning
workflows and model evaluation.

Potential future tables:

- ml.training_features
- ml.model_predictions
- ml.model_metrics
- ml.experiment_runs

The schema will primarily store structured features,
predictions and experiment metadata.

Serialized model artifacts may be stored separately,
with references recorded in PostgreSQL.

Status: schema implemented, machine learning objects pending.

---

## 7. Database roles

Four dedicated PostgreSQL login roles have been created.

```mermaid
flowchart LR
    A[Administration]
    B[Database Migrations]
    C[Python ETL]
    D[Analytics and AI]

    A --> E[garmin_admin]
    B --> F[garmin_migrator]
    C --> G[garmin_app]
    D --> H[garmin_readonly]

    E --> I[(PostgreSQL)]
    F --> I
    G --> I
    H --> I

    style E fill:#dc2626,color:#ffffff
    style F fill:#d97706,color:#ffffff
    style G fill:#2563eb,color:#ffffff
    style H fill:#238636,color:#ffffff
    style I fill:#475569,color:#ffffff
```

### Role responsibilities

| Role | Responsibility |
|---|---|
| garmin_admin | Database administration |
| garmin_migrator | Schema ownership and structural changes |
| garmin_app | Application runtime and data ingestion |
| garmin_readonly | Reporting, analytics and AI exploration |

### Verified role attributes

| Role | Login | Superuser | Create DB | Create role |
|---|---|---|---|---|
| garmin_admin | Yes | Yes | Yes | Yes |
| garmin_migrator | Yes | No | No | No |
| garmin_app | Yes | No | No | No |
| garmin_readonly | Yes | No | No | No |

### Role separation

Administrative credentials must not be used for ordinary
data ingestion or interactive analytical workloads.

Database structural changes should be performed through
the migration role.

Application data operations should use the application role.

Jupyter notebooks and read-only analytical workloads should
use the reporting role.

Persisting machine learning predictions requires a dedicated
authorized write path rather than the read-only role.

---

## 8. Authentication and security

### 8.1 Password storage

PostgreSQL is configured to generate SCRAM-SHA-256 password
verifiers.

```sql
SHOW password_encryption;
```

Verified result:

```text
scram-sha-256
```

All four project roles have SCRAM-SHA-256 password
verifiers.

### 8.2 Credential verification

| Role | SCRAM storage verified | SCRAM login demonstrated |
|---|---|---|
| garmin_admin | Yes | Not independently confirmed |
| garmin_migrator | Yes | Yes |
| garmin_app | Yes | Yes |
| garmin_readonly | Yes | Yes |

The three non-administrative roles were successfully tested
over the container network with SCRAM authentication explicitly
required by the client.

### 8.3 Active authentication configuration

The last verified active PostgreSQL authentication file was:

```text
/var/lib/postgresql/18/docker/pg_hba.conf
```

The existing authentication policy includes:

| Connection type | Authentication |
|---|---|
| Unix domain sockets | trust |
| IPv4 loopback | trust |
| IPv6 loopback | trust |
| Other host connections | scram-sha-256 |

Local replication trust rules are also present.

The trust rules permit authentication without password
verification for matching connections.

Password storage and connection authentication are separate
PostgreSQL configuration mechanisms.

### 8.4 Proposed authentication hardening

A custom authentication policy has been prepared at:

```text
infrastructure/postgres/config/pg_hba.conf
```

Its intended policy is:

```text
local   replication   all                   reject
host    replication   all   0.0.0.0/0       reject
host    replication   all   ::/0            reject

local   all           all                   scram-sha-256
host    all           all   0.0.0.0/0       scram-sha-256
host    all           all   ::/0            scram-sha-256
```

This configuration has been created but has not been
activated.

Activation requires:

1. Administrator password verification.
2. Recovery procedure preparation.
3. PostgreSQL configuration integration.
4. Authentication rule validation.
5. Verification of all database roles.

The custom policy must be reviewed before expanding the
database network exposure or deploying outside the local
development environment.

### 8.5 Sensitive personal data

Garmin data may include sensitive personal information,
including health metrics, location history and activity routes.

The project must avoid committing:

- Database credentials.
- Garmin credentials and access tokens.
- Personal activity exports.
- GPS coordinates and routes.
- Database dumps containing personal data.
- Notebook outputs containing sensitive information.
- Reports containing private health information.

Authentication does not replace authorization, transport
encryption, storage protection or backup security.

---

## 9. Authorization and privileges

The authorization model follows the principle of least
privilege.

### 9.1 Verified schema privileges

| Role | raw | core | analytics | ml |
|---|---|---|---|---|
| garmin_admin | Full | Full | Full | Full |
| garmin_migrator | Owner | Owner | Owner | Owner |
| garmin_app | USAGE | USAGE | USAGE | USAGE |
| garmin_readonly | None | USAGE | USAGE | USAGE |

The application and reporting roles cannot create objects
in the project schemas.

The reporting role does not have access to the raw schema.

### 9.2 Intended table-level privilege model

| Permission | Admin | Migrator | Application | Read-only |
|---|---|---|---|---|
| SELECT | Yes | Yes | Yes | Yes* |
| INSERT | Yes | Yes | Yes | No |
| UPDATE | Yes | Yes | Yes | No |
| DELETE | Yes | Yes | No | No |
| CREATE | Yes | Owner | No | No |
| ALTER | Yes | Owner | No | No |
| DROP | Yes | Owner | No | No |

*Reporting access excludes the raw schema.

The migrator permissions assume ownership of the managed
database objects.

The provisioning design includes table permissions and
default privileges for future objects created by the
migration role.

Table-level grants and default privileges require a
separate verification from schema-level permissions.

### 9.3 Authentication versus authorization

Authentication establishes the identity of the database
client.

Authorization determines the operations that identity is
allowed to perform.

```mermaid
flowchart TD
    A[Client connection]
    B{Authentication}
    C[Database identity]
    D{Authorization}
    E[Execute permitted operation]
    F[Reject operation]

    A --> B
    B -->|Success| C
    B -->|Failure| F
    C --> D
    D -->|Permitted| E
    D -->|Denied| F

    style E fill:#238636,color:#ffffff
    style F fill:#dc2626,color:#ffffff
```

---

## 10. Search paths

Role-specific search paths have been configured at the
database level.

| Role | Search path |
|---|---|
| garmin_migrator | core, raw, analytics, ml |
| garmin_app | core, raw, analytics, ml |
| garmin_readonly | analytics, core, ml |

For example, the application role can resolve:

```sql
SELECT * FROM activities;
```

to:

```sql
SELECT * FROM core.activities;
```

provided that the object exists in the expected schema
and the role has the required privileges.

Application SQL should generally use fully qualified
object names to avoid ambiguity.

A search path does not grant object permissions.

---

## 11. Initial data model

The initial database inventory contains one application
table:

```text
core.activities
```

### 11.1 Activities

The activities table represents individual Garmin activity
summaries.

The initial provisioning DDL defines the following structure.

```mermaid
erDiagram
    ACTIVITIES {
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
```

### 11.2 Data dictionary

| Column | PostgreSQL type | Description |
|---|---|---|
| activity_key | TEXT | Stable activity identifier |
| activity_date | DATE | Activity date |
| activity_type | TEXT | Activity category |
| distance_km | DOUBLE PRECISION | Distance in kilometers |
| duration_minutes | DOUBLE PRECISION | Duration in minutes |
| avg_heart_rate | DOUBLE PRECISION | Average heart rate in bpm |
| max_heart_rate | DOUBLE PRECISION | Maximum heart rate in bpm |
| calories | DOUBLE PRECISION | Reported calories |
| elevation_gain_m | DOUBLE PRECISION | Elevation gain in meters |
| imported_at | TIMESTAMPTZ | Record ingestion timestamp |

### 11.3 Initial constraints

The provisioning design defines:

- Primary key on activity_key.
- Mandatory activity date.
- Mandatory activity type.
- Automatic ingestion timestamp.
- Index on activity_date.

The existing table has been confirmed through the database
inventory. Its detailed column definitions and constraints
should be compared with the provisioning DDL before the
first production ingestion.

### 11.4 Data model limitations

The initial model is intentionally minimal.

It does not yet represent:

- Detailed activity timestamps.
- GPS tracks.
- Heart rate time series.
- Activity laps.
- Sleep stages.
- Heart rate variability.
- Recovery metrics.
- Individual sensor measurements.

These entities will be introduced incrementally according
to available source data and analytical requirements.

---

## 12. Data lifecycle

The target data processing workflow separates original,
structured, analytical and machine learning data.

```mermaid
flowchart TD
    A[Garmin Source Data]
    B[Python Extraction]
    C[(raw)]
    D[Validation and Cleaning]
    E[(core)]
    F[Aggregation]
    G[(analytics)]
    H[Feature Engineering]
    I[(ml)]
    J[Machine Learning Models]
    K[Predictions and Evaluation]
    L[Dashboards and AI Assistant]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    E --> H
    G --> H
    H --> I
    I --> J
    J --> K
    K --> I
    K --> L
    G --> L

    style C fill:#64748b,color:#ffffff
    style E fill:#2563eb,color:#ffffff
    style G fill:#7c3aed,color:#ffffff
    style I fill:#db2777,color:#ffffff
```

### Stage 1 — Extraction

Retrieve original activity and health records from an
authorized Garmin source or personal data export.

### Stage 2 — Raw storage

Preserve original source records and ingestion metadata.

### Stage 3 — Transformation

Normalize units, timestamps, identifiers and data types.

Validate records and handle missing or duplicate data.

### Stage 4 — Structured storage

Insert validated records into the core schema.

Use stable identifiers to support repeatable ingestion.

### Stage 5 — Analytics

Generate aggregated statistics and historical comparisons.

### Stage 6 — Feature engineering

Prepare numerical and categorical model inputs.

Potential features include:

- Average running pace.
- Weekly training volume.
- Elevation-adjusted activity summaries.
- Rolling training statistics.
- Historical heart rate trends.
- Activity frequency.

### Stage 7 — Machine learning

Train and evaluate models using prepared datasets.

Maintain temporal separation between training and
evaluation data to reduce information leakage.

### Stage 8 — AI applications

Consume analytical datasets and model predictions through
notebooks, dashboards and future AI applications.

This lifecycle is the target design, not the current
implementation status.

---

## 13. Configuration management

Database credentials and connection settings are managed
through local environment variables.

### 13.1 Environment variables

| Variable | Purpose |
|---|---|
| POSTGRES_HOST | Database hostname |
| POSTGRES_PORT | Database port |
| POSTGRES_DB | Database name |
| POSTGRES_USER | Administrator username |
| POSTGRES_PASSWORD | Administrator password |
| POSTGRES_MIGRATOR_USER | Migration username |
| POSTGRES_MIGRATOR_PASSWORD | Migration password |
| POSTGRES_APP_USER | Application username |
| POSTGRES_APP_PASSWORD | Application password |
| POSTGRES_READONLY_USER | Reporting username |
| POSTGRES_READONLY_PASSWORD | Reporting password |

### 13.2 Configuration files

| File | Git policy | Purpose |
|---|---|---|
| .env | Excluded | Local credentials |
| .env.example | Version controlled | Configuration template |
| compose.yaml | Version controlled | Container configuration |
| pg_hba.conf | Intended for version control | Authentication policy |
| SQL provisioning files | Version controlled | Database configuration |

### 13.3 Secret management

The local .env file has restricted filesystem permissions.

```text
600
```

The environment template contains no actual passwords.

Each database role uses separate credentials.

Changing a password in .env does not automatically change
the corresponding PostgreSQL role password.

Credential changes must be synchronized with PostgreSQL.

For a deployed environment, credentials should be managed
through an appropriate secrets management solution.

---

## 14. Infrastructure files

The intended database infrastructure layout is:

```text
infrastructure/
└── postgres/
    ├── config/
    │   └── pg_hba.conf
    └── init/
        ├── 01_roles.sql
        ├── 02_schemas.sql
        ├── 03_privileges.sql
        └── 04_search_path.sql

scripts/
└── create_activities.sql
```

### File responsibilities

| File | Responsibility |
|---|---|
| compose.yaml | Container, network and storage configuration |
| pg_hba.conf | Proposed authentication policy |
| 01_roles.sql | Database role creation |
| 02_schemas.sql | Schema creation and ownership |
| 03_privileges.sql | Existing and default permissions |
| 04_search_path.sql | Role-specific search paths |
| create_activities.sql | Initial activities table definition |

### Provisioning sequence

```mermaid
flowchart TD
    A[Start PostgreSQL container]
    B[Initialize database]
    C[Create database roles]
    D[Configure role passwords]
    E[Create project schemas]
    F[Configure privileges]
    G[Configure search paths]
    H[Create application tables]
    I[Verify database configuration]

    A --> B --> C --> D --> E --> F --> G --> H --> I
```

The provisioning sequence describes the logical order
of operations.

The current Compose configuration does not automatically
mount or execute all project provisioning scripts.

Database provisioning has been performed separately from
container initialization.

A fully automated database reconstruction workflow remains
a future improvement.

---

## 15. Architecture decisions

### ADR-001 — PostgreSQL as the central repository

Decision: use PostgreSQL as the primary structured data store.

Rationale:

- Relational data integrity.
- SQL-based analysis.
- Transaction support.
- Integration with Python.
- Support for structured and semi-structured records.
- Persistent historical storage.

### ADR-002 — Containerized database

Decision: run PostgreSQL using Podman.

Rationale:

- Isolation from the host operating system.
- Reproducible development infrastructure.
- Explicit network configuration.
- Independent container and storage lifecycles.

### ADR-003 — Single database with multiple schemas

Decision: use one database with four project schemas.

Rationale:

- Logical separation of datasets.
- Simplified cross-schema queries.
- Centralized administration.
- Independent schema privileges.
- Reduced infrastructure complexity.

### ADR-004 — Dedicated database roles

Decision: separate administrative, migration, application
and analytical identities.

Rationale:

- Least privilege.
- Reduced use of administrative credentials.
- Separation of structural and runtime operations.
- Safer interactive experimentation.

### ADR-005 — Preserve original source data

Decision: reserve a raw schema for original source records.

Rationale:

- Reprocessing.
- Auditing.
- Validation of transformations.
- Retention of information not included in the initial model.

Implementation of raw record storage remains pending.

### ADR-006 — Direct Python database connectivity

Decision: use direct database connectivity for trusted
local Python applications and analytical notebooks.

Rationale:

- Reduced implementation complexity.
- Direct integration with data science libraries.
- No immediate requirement for an additional REST API.

A dedicated API may be introduced if external applications
or additional users require controlled access.

### ADR-007 — Incremental database development

Decision: introduce additional tables and migrations as
actual data requirements emerge.

Rationale:

- Avoid speculative data modeling.
- Prioritize AI and data science development.
- Reduce unnecessary infrastructure work.
- Adapt the model to real Garmin data.

---

## 16. Implementation status

### 16.1 Verified database inventory

Inventory recorded on 2026-12-29.

| Component | Observed value |
|---|---|
| PostgreSQL version | 18.7 |
| Database name | garmin_pulse |
| Database size | 7830 kB |
| Project login roles | 4 |
| Project schemas | 4 |
| User tables | 1 |
| User views | 0 |
| Estimated activity rows | 0 |

The row count is based on PostgreSQL statistics and is
not an exact COUNT query.

Database size includes PostgreSQL internal structures
and does not indicate the presence of Garmin records.

### 16.2 Completed

- [x] PostgreSQL container infrastructure
- [x] Persistent volume configuration
- [x] Localhost-only host port publishing
- [x] Database creation
- [x] Dedicated database roles
- [x] Role password storage
- [x] SCRAM verification for three application roles
- [x] Environment file protection
- [x] Project schema creation
- [x] Schema ownership
- [x] Schema-level privilege configuration
- [x] Role-specific search paths
- [x] Initial activities table creation
- [x] Database inventory inspection
- [x] Custom authentication policy file preparation

### 16.3 Pending verification

- [ ] Independent administrator SCRAM authentication
- [ ] Complete table-level privilege verification
- [ ] Default privilege verification
- [ ] Detailed activity table definition verification
- [ ] Host-side Python database connectivity
- [ ] Full infrastructure reconstruction test

### 16.4 Deferred infrastructure improvements

- [ ] Activate custom authentication policy
- [ ] Automated database provisioning
- [ ] Database backup and restore procedure
- [ ] Automated migration management
- [ ] Database monitoring
- [ ] Deployment-specific security configuration

### 16.5 Data and AI development

- [ ] Historical Garmin data acquisition
- [ ] Raw data persistence
- [ ] Automated activity ingestion
- [ ] Data quality validation
- [ ] Analytical datasets
- [ ] Exploratory data analysis
- [ ] Feature engineering
- [ ] Machine learning experiments
- [ ] Model evaluation and prediction storage
- [ ] AI application development

---

## 17. Future developments

The initial database foundation is sufficiently advanced
to begin data acquisition and ingestion development.

The immediate priorities are:

1. Retrieve historical Garmin activity data.
2. Inspect and understand the source data structure.
3. Validate the initial activity data model.
4. Implement repeatable Python ingestion.
5. Populate PostgreSQL.
6. Retrieve structured data into Pandas.
7. Begin exploratory data analysis.
8. Develop machine learning experiments.

Additional infrastructure should be introduced when it
supports a concrete analytical or operational requirement.

The long-term objective is to provide a reliable data
foundation for personal sports analytics, machine learning
and artificial intelligence applications.

---

## Document history

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-29 | Initial database architecture and verified infrastructure baseline |
