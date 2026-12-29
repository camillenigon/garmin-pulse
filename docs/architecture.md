# Garmin Pulse — Architecture and Implementation

> Technical architecture, infrastructure design, engineering decisions,
> implementation progress and development roadmap.

| Property | Value |
|---|---|
| Project | Garmin Pulse |
| Document version | 0.1.0 |
| Last updated | 2026-12-28 |
| Development phase | Database infrastructure |
| Environment | Local development |
| Status | In progress |

---

## Table of contents

1. [Project overview](#1-project-overview)
2. [Engineering principles](#2-engineering-principles)
3. [Technology stack](#3-technology-stack)
4. [System architecture](#4-system-architecture)
5. [Repository structure](#5-repository-structure)
6. [Container infrastructure](#6-container-infrastructure)
7. [PostgreSQL architecture](#7-postgresql-architecture)
8. [Database roles and security](#8-database-roles-and-security)
9. [Database initialization](#9-database-initialization)
10. [Schema architecture](#10-schema-architecture)
11. [Authentication and authorization](#11-authentication-and-authorization)
12. [Environment configuration](#12-environment-configuration)
13. [Secret management](#13-secret-management)
14. [Database migrations](#14-database-migrations)
15. [Data architecture](#15-data-architecture)
16. [Data privacy](#16-data-privacy)
17. [Development commands](#17-development-commands)
18. [Architecture decisions](#18-architecture-decisions)
19. [Implementation progress](#19-implementation-progress)
20. [Development roadmap](#20-development-roadmap)
21. [Current checkpoint](#21-current-checkpoint)
22. [Engineering glossary](#22-engineering-glossary)

---

# 1. Project overview

## 1.1 Purpose

Garmin Pulse is a personal health, fitness and activity data platform
designed to collect, persist, process and analyze Garmin data.

The project aims to provide a maintainable and extensible foundation
for understanding personal fitness, training performance, recovery
and health-related trends.

The implementation also serves as a practical software engineering
and data engineering learning project.

## 1.2 Primary objectives

- Collect activity and health data from Garmin.
- Persist historical data in PostgreSQL.
- Maintain a structured and consistent data model.
- Support repeatable and incremental data ingestion.
- Prevent duplicate records.
- Enable historical analysis and reporting.
- Develop reusable data processing components.
- Support future visualization and dashboard capabilities.
- Protect sensitive personal information.
- Maintain reproducible development infrastructure.

## 1.3 Potential future capabilities

- Activity history.
- Training volume analysis.
- Heart rate analysis.
- Sleep and recovery analysis.
- Running and cycling performance.
- Personal records.
- Training load monitoring.
- Long-term health trends.
- Interactive dashboards.
- Automated data synchronization.
- Application programming interface (API).

These capabilities are planned possibilities and have not yet
been implemented.

---

# 2. Engineering principles

The project follows a set of engineering principles intended to
support maintainability, security and long-term development.

## 2.1 Separation of concerns

Infrastructure, configuration, database migrations, application
logic, data ingestion and analytics should have clearly defined
responsibilities.

```text
Infrastructure
    └── Environment and service provisioning

Database initialization
    └── Roles, schemas and permissions

Database migrations
    └── Tables, indexes and constraints

Application
    └── Business logic and orchestration

Data ingestion
    └── External data acquisition and processing

Analytics
    └── Reporting and derived metrics
```

## 2.2 Principle of least privilege

Each database account and application component should receive
only the permissions necessary to perform its responsibilities.

Administrative credentials must not be used for ordinary application
execution.

## 2.3 Reproducibility

A development environment should be reproducible from:

- Version-controlled infrastructure definitions.
- Database initialization scripts.
- Database migrations.
- Dependency definitions.
- Documented configuration requirements.
- Separately managed secrets.

## 2.4 Idempotency

Infrastructure initialization and future ingestion processes should
be designed to tolerate repeated execution without introducing
unintended state changes.

Examples:

- Creating a database role only when it does not exist.
- Avoiding duplicate activity imports.
- Applying database migrations only once.
- Supporting safe retries of ingestion operations.

## 2.5 Infrastructure as code

Infrastructure configuration should be represented through
version-controlled files instead of undocumented manual operations.

## 2.6 Explicit configuration

Security-sensitive settings should be declared explicitly where
practical, rather than relying exclusively on implicit defaults.

## 2.7 Security by design

Security considerations should be incorporated throughout
development, including:

- Database permissions.
- Credential management.
- Personal data protection.
- Network exposure.
- Backup handling.
- Logging practices.

## 2.8 Incremental development

The project is implemented in small, independently verifiable
steps.

Each step should be understood, implemented and tested before
introducing additional complexity.

---

# 3. Technology stack

## 3.1 Current technology stack

| Technology | Responsibility | Status |
|---|---|---|
| macOS | Development operating system | Implemented |
| Zsh | Command-line shell | Implemented |
| Git | Version control | Implemented |
| Podman | Container runtime | Implemented |
| Podman Compose | Container orchestration interface | Implemented |
| Docker Compose provider | External Compose implementation | Verified |
| PostgreSQL | Relational database | Implemented |
| SQL | Database definition and manipulation | Implemented |
| PL/pgSQL | Procedural database initialization | Implemented |
| psql | PostgreSQL command-line client | Implemented |
| Markdown | Technical documentation | In progress |

## 3.2 Planned technology stack

| Technology | Responsibility | Status |
|---|---|---|
| Python | Application and data processing | Planned |
| SQLAlchemy | Database access and ORM | Planned |
| Alembic | Database schema migrations | Planned |
| PostgreSQL Python driver | Database connectivity | Planned |
| pytest | Automated testing | Planned |
| Ruff | Code quality and formatting | Planned |
| Garmin integration | External data acquisition | Planned |
| Analytics libraries | Data processing and analysis | To be determined |
| Visualization framework | Dashboards and reporting | To be determined |
| API framework | Application interface | To be determined |

Exact versions and dependency management decisions should be
documented when each component is introduced.

---

# 4. System architecture

## 4.1 Target architecture

The intended architecture separates data acquisition, application
processing, persistence and data consumption.

```mermaid
flowchart TD
    A[Garmin Connect API]
    B[Python Data Ingestion]
    C[Validation and Transformation]
    D[Application and Business Logic]
    E[Database Access Layer - SQLAlchemy]
    F[(PostgreSQL)]
    G[Analytics and Reporting]
    H[Dashboards]
    I[Database Migrations - Alembic]
    J[Infrastructure Provisioning - Podman and SQL]

    A -->|Extract| B
    B --> C
    C -->|Transform| D
    D --> E
    E -->|Load| F

    I -->|Manage database structure| F
    J -->|Configure infrastructure| F

    F --> G
    G --> H

    style A fill:#2563eb,color:#ffffff
    style F fill:#15803d,color:#ffffff
    style I fill:#d97706,color:#ffffff
    style J fill:#d97706,color:#ffffff
```

## 4.2 Architectural layers

### External data layer

Responsible for communicating with authorized Garmin data sources.

Potential responsibilities:

- Authentication.
- Data acquisition.
- Historical activity retrieval.
- Incremental synchronization.
- External service error handling.

### Ingestion layer

Responsible for receiving and processing external data.

Potential responsibilities:

- Data extraction.
- Input validation.
- Data normalization.
- Duplicate detection.
- Import orchestration.
- Retry management.

### Application layer

Responsible for business logic and application-specific operations.

Potential responsibilities:

- Activity management.
- Health metric processing.
- Derived calculations.
- Data consistency rules.
- Use-case orchestration.

### Persistence layer

Responsible for database access.

Potential responsibilities:

- Database connections.
- Transactions.
- Object-relational mapping.
- Queries.
- Data persistence.
- Repository implementations.

### Database layer

Responsible for durable storage and relational data integrity.

Responsibilities:

- Tables.
- Constraints.
- Relationships.
- Indexes.
- Database permissions.
- Transactions.
- Persistent storage.

### Analytics layer

Responsible for consuming stored data and generating useful insights.

Potential responsibilities:

- Statistical analysis.
- Aggregations.
- Historical comparisons.
- Performance indicators.
- Reporting.
- Visualization.

## 4.3 Current implemented architecture

At the current development stage, the infrastructure and initial
database role provisioning are implemented.

```mermaid
flowchart TD
    A[macOS]
    B[Zsh Terminal]
    C[Podman Compose]
    D[PostgreSQL Container]
    E[psql]
    F[(garmin_pulse)]
    G[Persistent Database Storage]
    H[SQL Initialization Scripts]
    I[Local Environment Configuration]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    H --> B
    I --> C
```

The Python application, ingestion pipeline and analytics components
have not yet been connected to this infrastructure.

---

# 5. Repository structure

## 5.1 Current relevant repository structure

```text
garmin-pulse/
│
├── docs/
│   └── architecture.md
│
├── infrastructure/
│   └── postgres/
│       └── init/
│           ├── 01_roles.sql
│           ├── 02_schemas.sql
│           ├── 03_privileges.sql
│           └── 04_search_path.sql
│
├── .env
├── .gitignore
└── [Compose configuration]
```

The diagram focuses on the infrastructure components covered
by the current implementation checkpoint.

## 5.2 Proposed future repository structure

```text
garmin-pulse/
│
├── docs/
│   ├── architecture.md
│   ├── database.md
│   ├── development.md
│   ├── data-model.md
│   ├── security.md
│   └── decisions/
│
├── infrastructure/
│   └── postgres/
│       ├── init/
│       │   ├── 01_roles.sql
│       │   ├── 02_schemas.sql
│       │   ├── 03_privileges.sql
│       │   └── 04_search_path.sql
│       └── config/
│
├── migrations/
│   ├── versions/
│   └── env.py
│
├── src/
│   └── garmin_pulse/
│       ├── __init__.py
│       ├── config/
│       ├── database/
│       ├── models/
│       ├── repositories/
│       ├── services/
│       ├── ingestion/
│       ├── analytics/
│       └── main.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── data/
│   └── private/
│
├── .env
├── .env.example
├── .gitignore
├── compose.yaml
├── alembic.ini
├── pyproject.toml
└── README.md
```

The future structure is provisional and should evolve according
to actual project requirements.

## 5.3 Directory responsibilities

| Directory | Responsibility |
|---|---|
| `docs/` | Technical documentation |
| `docs/decisions/` | Architecture decision records |
| `infrastructure/` | Infrastructure provisioning |
| `infrastructure/postgres/` | PostgreSQL configuration |
| `infrastructure/postgres/init/` | Initial database provisioning |
| `migrations/` | Application schema evolution |
| `src/` | Python application source code |
| `tests/` | Automated tests |
| `data/private/` | Local, non-version-controlled personal data |

---

# 6. Container infrastructure

## 6.1 Container runtime

Podman is used to manage the local PostgreSQL container.

The development environment uses the following components:

```text
macOS
│
└── Podman machine
    │
    └── Container runtime
        │
        └── PostgreSQL container
            │
            ├── PostgreSQL server
            ├── psql
            └── Persistent database storage
```

## 6.2 Compose provider

The following command is used to manage Compose services:

```bash
podman compose
```

The current environment reports the following external provider:

```text
/usr/local/bin/docker-compose
```

The following informational message is expected:

```text
Executing external compose provider
"/usr/local/bin/docker-compose"
```

This message does not indicate a PostgreSQL error.

## 6.3 PostgreSQL service

| Property | Value |
|---|---|
| Compose service | `postgres` |
| Database | `garmin_pulse` |
| Administrative role | `garmin_admin` |
| Container database port | `5432` |
| Published host port | Configured through project environment |
| Application schema | `garmin` (planned) |
| Storage | Persistent database storage |

## 6.4 Persistence

Database storage must remain independent of the container lifecycle.

Stopping or recreating a container should not unintentionally
remove the underlying PostgreSQL data.

```text
PostgreSQL Container
        │
        ▼
Persistent Storage
        │
        ├── Database objects
        ├── Data
        ├── Database roles
        └── PostgreSQL cluster state
```

Destructive volume operations should not be used as a routine
development troubleshooting technique.

---

# 7. PostgreSQL architecture

## 7.1 Cluster hierarchy

PostgreSQL organizes database infrastructure into several levels.

```text
PostgreSQL Cluster
│
├── Roles
│   ├── garmin_admin
│   ├── garmin_migrator
│   ├── garmin_app
│   └── garmin_readonly
│
├── Database: postgres
│
├── Database: template0
│
├── Database: template1
│
└── Database: garmin_pulse
    │
    ├── pg_catalog
    ├── information_schema
    ├── public
    └── garmin (planned)
```

## 7.2 Cluster

A PostgreSQL cluster represents a collection of databases managed
by a PostgreSQL server instance using a common data directory.

Database roles exist at the cluster level.

## 7.3 Database

The application database is:

```text
garmin_pulse
```

It will contain the application's schemas and database objects.

## 7.4 Schema

A schema provides a namespace within a database.

The dedicated application schema will be named:

```text
garmin
```

The schema has not yet been created.

## 7.5 Database objects

Future database objects may include:

- Tables.
- Views.
- Materialized views.
- Indexes.
- Sequences.
- Constraints.
- Functions.

Application objects should be managed through database migrations.

---

# 8. Database roles and security

## 8.1 Role architecture

Four dedicated PostgreSQL roles have been established.

```mermaid
flowchart TD
    A[PostgreSQL Cluster]

    A --> B[Administration]
    A --> C[Schema Management]
    A --> D[Application Runtime]
    A --> E[Analytics]

    B --> F[garmin_admin]
    C --> G[garmin_migrator]
    D --> H[garmin_app]
    E --> I[garmin_readonly]
```

These connections represent responsibilities, not PostgreSQL
role memberships or inherited permissions.

## 8.2 garmin_admin

Administrative account.

Responsibilities:

- Database administration.
- Role management.
- Database creation.
- Infrastructure provisioning.
- Permission management.
- Administrative maintenance.
- Infrastructure troubleshooting.

The account currently has superuser privileges.

It must not be used by the ordinary Python application.

## 8.3 garmin_migrator

Database schema management account.

Planned responsibilities:

- Owning the application schema.
- Owning application database objects.
- Creating tables.
- Modifying table structures.
- Creating indexes.
- Managing constraints.
- Executing Alembic migrations.

The role exists, but schema ownership and object privileges have
not yet been configured.

## 8.4 garmin_app

Application runtime account.

Planned responsibilities:

- Importing activity records.
- Reading application data.
- Inserting new records.
- Updating existing records.
- Persisting health metrics.

The application should not initially receive permission to:

- Drop tables.
- Alter database structures.
- Create application tables.
- Delete records.
- Manage database roles.
- Create databases.

## 8.5 garmin_readonly

Reporting and analytics account.

Planned responsibilities:

- Reading application data.
- Data exploration.
- Reporting.
- Dashboard integration.
- Analytics.

The account should not have permission to modify application data
or database structures.

## 8.6 Verified role attributes

The following attributes have been verified through
`pg_catalog.pg_roles`.

| Role | Login | Superuser | Create DB | Create Role | Replication | Bypass RLS |
|---|---|---|---|---|---|---|
| garmin_admin | Yes | Yes | Yes | Yes | Yes | Yes |
| garmin_migrator | Yes | No | No | No | No | No |
| garmin_app | Yes | No | No | No | No | No |
| garmin_readonly | Yes | No | No | No | No | No |

## 8.7 Target permission matrix

The following matrix represents the intended effective permissions
for application objects in the `garmin` schema.

It is not yet fully implemented.

| Permission | Admin | Migrator | App | Readonly |
|---|---|---|---|---|
| CONNECT | Yes | Yes | Yes | Yes |
| Schema USAGE | Yes | Yes | Yes | Yes |
| Schema CREATE | Yes | Yes | No | No |
| SELECT | Yes | Yes | Yes | Yes |
| INSERT | Yes | Yes | Yes | No |
| UPDATE | Yes | Yes | Yes | No |
| DELETE | Yes | Yes | No | No |
| TRUNCATE | Yes | Yes | No | No |
| CREATE TABLE | Yes | Yes | No | No |
| ALTER TABLE | Yes | Yes | No | No |
| DROP TABLE | Yes | Yes | No | No |
| CREATE DATABASE | Yes | No | No | No |
| CREATE ROLE | Yes | No | No | No |
| SUPERUSER | Yes | No | No | No |

The application will also require appropriate sequence privileges
where applicable.

## 8.8 Role attributes versus object privileges

Role attributes determine capabilities such as:

- Login.
- Superuser access.
- Database creation.
- Role creation.
- Replication.
- Row-level security bypass.

Object privileges determine access to:

- Databases.
- Schemas.
- Tables.
- Sequences.
- Functions.
- Other database objects.

Ownership determines additional capabilities, including the ability
to alter and drop owned objects.

These mechanisms must be considered independently when designing
database permissions.

---

# 9. Database initialization

## 9.1 Initialization structure

Database initialization scripts are located under:

```text
infrastructure/postgres/init/
```

The scripts are numbered to communicate their required execution
order.

```text
01_roles.sql
      │
      ▼
02_schemas.sql
      │
      ▼
03_privileges.sql
      │
      ▼
04_search_path.sql
      │
      ▼
Database ready for migrations
```

## 9.2 Script responsibilities

| Script | Responsibility | Status |
|---|---|---|
| `01_roles.sql` | Create dedicated roles | Implemented |
| `02_schemas.sql` | Create application schema and assign ownership | Pending |
| `03_privileges.sql` | Configure database and object access | Pending |
| `04_search_path.sql` | Configure schema resolution | Pending |

## 9.3 Role initialization

The role initialization script creates:

- `garmin_migrator`
- `garmin_app`
- `garmin_readonly`

The existing administrative role is preserved.

Each new role is explicitly configured with:

```sql
LOGIN
NOSUPERUSER
NOCREATEDB
NOCREATEROLE
NOREPLICATION
NOBYPASSRLS
```

Passwords are not stored in initialization scripts.

## 9.4 Idempotency

The role initialization script uses PL/pgSQL anonymous blocks.

Example:

```sql
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_roles
        WHERE rolname = 'garmin_app'
    ) THEN

        CREATE ROLE garmin_app WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;

        RAISE NOTICE 'Role garmin_app created';

    ELSE

        RAISE NOTICE 'Role garmin_app already exists';

    END IF;
END
$$;
```

This pattern supports repeated sequential execution without
attempting to recreate an existing role.

The current implementation:

- Creates missing roles.
- Preserves existing roles.
- Preserves existing passwords.
- Produces informational notices.

It does not automatically correct configuration drift in existing
roles or coordinate concurrent provisioning executions.

Role creation has been verified. Repeat-execution test results
remain to be recorded.

## 9.5 Script execution

Execute from the repository root:

```bash
podman compose exec -T postgres \
  psql -X \
  -U garmin_admin \
  -d garmin_pulse \
  -v ON_ERROR_STOP=1 \
  --single-transaction \
  -f - \
  < infrastructure/postgres/init/01_roles.sql
```

### Command explanation

| Option | Responsibility |
|---|---|
| `exec` | Execute inside a running container |
| `-T` | Disable pseudo-terminal allocation |
| `-X` | Ignore psql startup configuration |
| `-U` | Database role |
| `-d` | Target database |
| `ON_ERROR_STOP=1` | Stop on SQL errors |
| `--single-transaction` | Execute the script transactionally |
| `-f -` | Read SQL from standard input |
| `<` | Redirect the local SQL file into the command |

## 9.6 Verified execution result

```text
DO
psql:<stdin>:42: NOTICE:  Role garmin_migrator created
DO
psql:<stdin>:71: NOTICE:  Role garmin_app created
DO
psql:<stdin>:100: NOTICE:  Role garmin_readonly created
```

The roles were subsequently verified through PostgreSQL system
catalog queries.

## 9.7 Initialization strategy

The current provisioning method executes SQL scripts explicitly
against an existing database.

It does not require:

- Dropping the database.
- Recreating PostgreSQL storage.
- Deleting volumes.
- Restarting the database container.

Automatic first-start provisioning may be evaluated later.

The existence of files in the local `init/` directory does not
automatically cause PostgreSQL to execute them.

---

# 10. Schema architecture

## 10.1 Dedicated application schema

The intended application schema is:

```text
garmin
```

The project will avoid placing application tables directly in the
default `public` schema.

## 10.2 Target ownership

| Object | Intended owner |
|---|---|
| Application database | Administrative/provisioning role |
| `garmin` schema | `garmin_migrator` |
| Application tables | `garmin_migrator` |
| Application sequences | `garmin_migrator` |
| Application views | `garmin_migrator` |
| Migration metadata | `garmin_migrator` |

Existing database ownership should be inspected before implementing
schema provisioning.

## 10.3 Proposed schema hierarchy

```text
Database: garmin_pulse
│
├── pg_catalog
│   └── PostgreSQL system catalogs
│
├── information_schema
│   └── Standardized database metadata
│
├── public
│   └── Default PostgreSQL schema
│
└── garmin
    ├── activities
    ├── activity_laps
    ├── activity_metrics
    ├── daily_health_metrics
    ├── sleep_sessions
    └── ingestion_runs
```

The listed application tables are conceptual and have not yet
been finalized or created.

## 10.4 Search path

PostgreSQL uses `search_path` to resolve unqualified object names.

Example of an explicitly qualified query:

```sql
SELECT *
FROM garmin.activities;
```

Example of an unqualified query:

```sql
SELECT *
FROM activities;
```

Application roles will receive an intentional database-specific
search path after the dedicated application schema is created.

The final configuration should avoid writable, untrusted schemas
in privileged search paths.

## 10.5 Default privileges

The permissions implementation should address both:

- Existing database objects.
- Future database objects created by migrations.

PostgreSQL default privileges will need to be configured for the
actual object-creating role, `garmin_migrator`.

This is necessary to avoid manually granting permissions after
every database migration.

---

# 11. Authentication and authorization

## 11.1 Authentication

Authentication answers:

> Who is connecting?

Authentication is controlled through mechanisms including:

- Database role login attributes.
- Passwords.
- PostgreSQL authentication methods.
- `pg_hba.conf`.

## 11.2 Authorization

Authorization answers:

> What is the authenticated identity allowed to do?

Authorization is controlled through:

- Role attributes.
- Object ownership.
- Role membership.
- GRANT.
- REVOKE.
- Schema permissions.
- Default privileges.

## 11.3 Current PostgreSQL authentication configuration

The following authentication configuration was inspected using
`pg_catalog.pg_hba_file_rules`.

| Line | Type | Database | User | Address | Method |
|---|---|---|---|---|---|
| 117 | local | all | all | — | trust |
| 119 | host | all | all | 127.0.0.1 | trust |
| 121 | host | all | all | ::1 | trust |
| 124 | local | replication | all | — | trust |
| 125 | host | replication | all | 127.0.0.1 | trust |
| 126 | host | replication | all | ::1 | trust |
| 128 | host | all | all | all | scram-sha-256 |

## 11.4 Authentication rule evaluation

PostgreSQL selects the first matching authentication rule.

```text
Connection request
        │
        ▼
Connection type
        │
        ▼
Target database
        │
        ▼
Requested role
        │
        ▼
Client address
        │
        ▼
First matching authentication rule
        │
        ▼
Authentication
```

An authentication failure does not cause PostgreSQL to try the
next matching rule.

## 11.5 Local connections

The following command executes `psql` inside the container:

```bash
podman compose exec postgres \
  psql -U garmin_admin -d garmin_pulse
```

Without an overriding hostname setting, this normally establishes
a Unix-domain socket connection.

The current local authentication configuration uses `trust`,
which explains why this connection can succeed without entering
a password.

## 11.6 TCP/IP connections

The current configuration includes a general SCRAM-SHA-256 rule
for ordinary TCP/IP connections not matched by earlier rules.

```text
macOS Application
        │
        │ TCP/IP
        ▼
Podman port forwarding
        │
        ▼
PostgreSQL Container
        │
        ▼
Matching pg_hba.conf rule
```

The actual authentication path from the macOS application must
be tested.

A successful connection using a `trust` rule does not demonstrate
that a password has been configured correctly.

## 11.7 Password authentication strategy

The intended password authentication mechanism is:

```text
SCRAM-SHA-256
```

SCRAM stands for Salted Challenge Response Authentication Mechanism.

The current `password_encryption` setting still needs to be verified.

```sql
SHOW password_encryption;
```

The expected result is:

```text
scram-sha-256
```

## 11.8 Security considerations

The current `trust` rules are a local development configuration
and should not be considered a production security baseline.

Before deploying outside the local development environment:

- Review authentication rules.
- Remove unnecessary trust authentication.
- Restrict database network exposure.
- Review privileged account usage.
- Evaluate encrypted database connections.
- Verify effective role permissions.
- Test access restrictions.

---

# 12. Environment configuration

## 12.1 Current environment variables

The following variable names have been confirmed in the local
`.env` file.

```dotenv
APP_ENV
LOG_LEVEL
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_HOST
POSTGRES_PORT
GARMIN_API_KEY
```

Actual values are deliberately excluded from this document.

## 12.2 Target environment configuration

The following configuration structure is proposed for
`.env.example`.

```dotenv
# Application
APP_ENV=development
LOG_LEVEL=INFO

# PostgreSQL infrastructure
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=garmin_pulse
POSTGRES_USER=garmin_admin
POSTGRES_PASSWORD=

# PostgreSQL migrations
GARMIN_MIGRATOR_USER=garmin_migrator
GARMIN_MIGRATOR_PASSWORD=

# PostgreSQL application runtime
GARMIN_APP_USER=garmin_app
GARMIN_APP_PASSWORD=

# PostgreSQL reporting
GARMIN_READONLY_USER=garmin_readonly
GARMIN_READONLY_PASSWORD=

# Garmin integration
GARMIN_API_KEY=
```

The published PostgreSQL host port should match the actual Compose
configuration.

## 12.3 Configuration responsibilities

| Variable | Responsibility |
|---|---|
| `APP_ENV` | Application environment |
| `LOG_LEVEL` | Logging verbosity |
| `POSTGRES_HOST` | Database hostname |
| `POSTGRES_PORT` | Database port |
| `POSTGRES_DB` | Database name |
| `POSTGRES_USER` | Administrative database account |
| `POSTGRES_PASSWORD` | Administrative password |
| `GARMIN_MIGRATOR_USER` | Migration account |
| `GARMIN_MIGRATOR_PASSWORD` | Migration password |
| `GARMIN_APP_USER` | Runtime database account |
| `GARMIN_APP_PASSWORD` | Runtime password |
| `GARMIN_READONLY_USER` | Reporting account |
| `GARMIN_READONLY_PASSWORD` | Reporting password |
| `GARMIN_API_KEY` | Garmin integration configuration |

The final Garmin authentication mechanism remains to be designed.

## 12.4 Configuration isolation

The future application should receive only the credentials required
for its responsibilities.

```text
Administrative operations
    └── POSTGRES_USER

Database migrations
    └── GARMIN_MIGRATOR_USER

Python application
    └── GARMIN_APP_USER

Analytics and reporting
    └── GARMIN_READONLY_USER
```

Storing variables in a local development file does not imply that
every process or container should receive every variable.

---

# 13. Secret management

## 13.1 Configuration files

| File | Purpose | Version controlled |
|---|---|---|
| `.env` | Actual local secrets | No |
| `.env.example` | Configuration template | Yes |
| `.gitignore` | Git exclusion rules | Yes |
| Compose configuration | Infrastructure configuration | Yes |
| SQL initialization scripts | Database provisioning | Yes |
| Documentation | Technical information | Yes |

## 13.2 Git protection

The current `.gitignore` includes:

```gitignore
# Credentials and secrets
.env
.env.*
!.env.example
secrets/
credentials/
tokens/
*.pem
*.key
```

This protects ordinary untracked local credential files from
accidental Git inclusion.

## 13.3 Verified Git configuration

The following command was executed:

```bash
git check-ignore -v .env
```

Verified output:

```text
.gitignore:18:.env      .env
```

The following command returned no output:

```bash
git ls-files -- .env
```

This confirms that `.env` was ignored and was not tracked in the
Git index at the time of verification.

Historical exposure has not been independently audited.

## 13.4 Local filesystem permissions

The planned local permission configuration is:

```bash
chmod 600 .env
```

Expected permissions:

```text
-rw-------
```

| Identity | Read | Write | Execute |
|---|---|---|---|
| Owner | Yes | Yes | No |
| Group | No | No | No |
| Others | No | No | No |

This restriction does not encrypt the file.

## 13.5 Database passwords

The following roles were created without explicitly assigned
passwords:

- `garmin_migrator`
- `garmin_app`
- `garmin_readonly`

Each role should receive an independent, randomly generated
password.

Passwords must not be included in:

- Version-controlled SQL scripts.
- Source code.
- Documentation.
- Shell command history.
- Application logs.
- Git commits.
- Shared terminal output.

Interactive PostgreSQL password assignment is planned.

Updating `.env` does not automatically modify passwords of
existing PostgreSQL roles.

## 13.6 Future secret management

If the project is deployed beyond local development, consider:

- Dedicated secret management.
- Per-service credential injection.
- Credential rotation.
- Environment separation.
- Encrypted backups.
- Restricted administrative access.

---

# 14. Database migrations

## 14.1 Migration strategy

Application database structures will be managed using Alembic.

Database migrations are intentionally separated from infrastructure
initialization.

| Infrastructure initialization | Database migrations |
|---|---|
| Roles | Tables |
| Schemas | Columns |
| Ownership | Indexes |
| Permissions | Constraints |
| Search paths | Relationships |
| Initial provisioning | Application schema evolution |
| SQL scripts | Alembic revisions |

## 14.2 Migration ownership

Alembic will connect using:

```text
garmin_migrator
```

This allows application database objects to be owned consistently
by the migration role.

## 14.3 Planned migration workflow

```mermaid
flowchart TD
    A[Modify SQLAlchemy Models]
    B[Generate Alembic Revision]
    C[Review Migration]
    D[Run Migration]
    E[Verify Database Schema]
    F[Run Integration Tests]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
```

Automatically generated migrations must be reviewed before
execution.

## 14.4 Migration considerations

Future Alembic configuration should address:

- Dedicated PostgreSQL schema.
- Migration metadata location.
- Schema-qualified objects.
- Default permissions.
- Upgrade and downgrade behavior.
- Transactional migration execution.
- Existing data preservation.
- Migration testing.

---

# 15. Data architecture

## 15.1 Target data flow

```mermaid
flowchart LR
    A[Garmin]
    B[Extraction]
    C[Validation]
    D[Transformation]
    E[Persistence]
    F[Analytics]
    G[Visualization]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
```

## 15.2 Data ingestion strategy

The future ingestion pipeline should support:

- Initial historical import.
- Incremental synchronization.
- Idempotent ingestion.
- Duplicate prevention.
- Data validation.
- Transaction management.
- Error reporting.
- Retry handling.
- Import history.

## 15.3 Potential data domains

| Domain | Potential information |
|---|---|
| Activities | Running, cycling and other workouts |
| Activity details | Laps, intervals and measurements |
| Heart rate | Average, maximum and historical measurements |
| Sleep | Duration and sleep-related metrics |
| Daily health | Daily aggregated health information |
| Recovery | Recovery-related measurements |
| Training | Workload and performance indicators |
| Ingestion | Import execution history and status |

Actual availability depends on the selected Garmin integration.

## 15.4 Conceptual data model

```mermaid
erDiagram
    ATHLETE ||--o{ ACTIVITY : performs
    ATHLETE ||--o{ DAILY_HEALTH : records
    ATHLETE ||--o{ SLEEP_SESSION : records
    ACTIVITY ||--o{ ACTIVITY_LAP : contains
    ACTIVITY ||--o{ ACTIVITY_METRIC : contains
    INGESTION_RUN ||--o{ ACTIVITY : imports
```

This model is illustrative only.

No application tables have been created and the final database
model remains to be designed.

## 15.5 Data modeling principles

The future data model should consider:

- Stable primary keys.
- External source identifiers.
- Unique constraints.
- Appropriate foreign keys.
- Explicit units of measurement.
- Time zone handling.
- Data quality.
- Source provenance.
- Import timestamps.
- Missing values.
- Historical record preservation.

## 15.6 Duplicate prevention

Future ingestion should avoid creating duplicate records when
the same external data is imported repeatedly.

The design should combine:

- Stable external identifiers.
- Database uniqueness constraints.
- Appropriate insert/update behavior.
- Transaction boundaries.
- Import tracking.

---

# 16. Data privacy

Garmin Pulse may process sensitive personal information.

Potentially sensitive information includes:

- GPS coordinates.
- Home and workplace locations.
- Exercise routes.
- Heart rate measurements.
- Sleep information.
- Health metrics.
- Personal activity history.
- Training schedules.

## 16.1 Git exclusions

The current `.gitignore` contains:

```gitignore
# Garmin personal data
data/private/
*.fit
*.tcx
*.gpx
```

Database storage and backups are also excluded:

```gitignore
# Database storage and backups
postgres_data/
backups/
*.dump
*.backup
*.sqlite
*.db
```

## 16.2 Privacy requirements

- Do not commit personal Garmin exports.
- Do not commit database backups.
- Do not include sensitive information in fixtures.
- Use synthetic or anonymized test data.
- Avoid logging sensitive payloads.
- Restrict database access.
- Protect backup locations.
- Avoid unnecessary collection of personal data.

## 16.3 Future privacy considerations

- Data retention policies.
- Secure deletion.
- Backup encryption.
- Data minimization.
- Location data protection.
- Access auditing.
- Secure export mechanisms.

---

# 17. Development commands

All commands assume execution from the repository root unless
otherwise specified.

## 17.1 Start infrastructure

```bash
podman compose up -d
```

## 17.2 Inspect running services

```bash
podman compose ps
```

## 17.3 Inspect containers

```bash
podman ps
```

## 17.4 Inspect PostgreSQL logs

```bash
podman compose logs postgres
```

Follow logs continuously:

```bash
podman compose logs -f postgres
```

## 17.5 Stop infrastructure

```bash
podman compose stop
```

## 17.6 Start existing services

```bash
podman compose start
```

## 17.7 Connect to PostgreSQL

```bash
podman compose exec postgres \
  psql -U garmin_admin -d garmin_pulse
```

Exit PostgreSQL:

```sql
\q
```

## 17.8 List databases

Inside `psql`:

```sql
\l
```

## 17.9 List schemas

```sql
\dn
```

## 17.10 List roles

```sql
\du
```

From the macOS terminal:

```bash
podman compose exec postgres \
  psql -U garmin_admin \
  -d garmin_pulse \
  -c "\du"
```

## 17.11 Inspect current connection

```sql
\conninfo
```

```sql
SELECT
    current_database(),
    current_user,
    session_user;
```

## 17.12 Inspect role attributes

```sql
SELECT
    rolname AS role_name,
    rolcanlogin AS login,
    rolsuper AS superuser,
    rolcreatedb AS create_db,
    rolcreaterole AS create_role,
    rolreplication AS replication,
    rolbypassrls AS bypass_rls
FROM pg_catalog.pg_roles
WHERE rolname LIKE 'garmin%'
ORDER BY rolname;
```

## 17.13 Inspect search path

```sql
SHOW search_path;
```

```sql
SELECT current_schemas(true);
```

## 17.14 Inspect password storage configuration

```sql
SHOW password_encryption;
```

## 17.15 Inspect authentication rules

```sql
SELECT
    line_number,
    type,
    database,
    user_name,
    address,
    auth_method
FROM pg_catalog.pg_hba_file_rules
ORDER BY line_number;
```

## 17.16 Execute role initialization

```bash
podman compose exec -T postgres \
  psql -X \
  -U garmin_admin \
  -d garmin_pulse \
  -v ON_ERROR_STOP=1 \
  --single-transaction \
  -f - \
  < infrastructure/postgres/init/01_roles.sql
```

## 17.17 Verify initialization files

```bash
ls -lh infrastructure/postgres/init/
```

## 17.18 Inspect Git status

```bash
git status
```

```bash
git status --short
```

## 17.19 Verify environment file protection

```bash
git check-ignore -v .env
```

```bash
git ls-files -- .env
```

## 17.20 Inspect environment variable names safely

```bash
grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env | cut -d '=' -f 1
```

This displays variable names without displaying their values.

## 17.21 Inspect environment file permissions

```bash
ls -l .env
```

## 17.22 Destructive operations

Do not execute volume deletion, database removal or destructive
reset operations without confirming the consequences and ensuring
that required data has been backed up.

---

# 18. Architecture decisions

This section records important architectural decisions made
during development.

## ADR-001 — Use PostgreSQL as the primary database

**Status:** Accepted

### Decision

Use PostgreSQL as the primary relational database.

### Rationale

- Relational integrity.
- Transaction support.
- Advanced SQL capabilities.
- Structured data modeling.
- Schema support.
- Fine-grained access control.
- Compatibility with Python database tooling.

### Consequences

Database provisioning, migrations and backup management become
explicit project responsibilities.

---

## ADR-002 — Use Podman for local infrastructure

**Status:** Accepted

### Decision

Run PostgreSQL in a container managed through Podman and Compose.

### Rationale

- Development environment isolation.
- Reproducible service configuration.
- Reduced host-level dependencies.
- Explicit infrastructure lifecycle management.

### Consequences

Developers must understand container networking, storage and
service configuration.

---

## ADR-003 — Separate database responsibilities into dedicated roles

**Status:** Accepted and partially implemented

### Decision

Use four database roles:

- `garmin_admin`
- `garmin_migrator`
- `garmin_app`
- `garmin_readonly`

### Rationale

- Principle of least privilege.
- Separation of administrative and application operations.
- Reduced impact of application errors.
- Clear ownership boundaries.
- Dedicated reporting access.

### Consequences

Role credentials and database privileges must be managed
independently.

---

## ADR-004 — Use a dedicated application schema

**Status:** Accepted, pending implementation

### Decision

Use the PostgreSQL schema `garmin` for application objects.

### Rationale

- Explicit namespace.
- Clear database object ownership.
- Improved permission management.
- Separation from default schemas.
- Easier database organization.

### Consequences

SQLAlchemy, Alembic and PostgreSQL search paths must account
for the dedicated schema.

---

## ADR-005 — Separate provisioning from migrations

**Status:** Accepted

### Decision

Use SQL initialization scripts for infrastructure provisioning
and Alembic for application database evolution.

### Rationale

Infrastructure and application database objects have different
lifecycles and security requirements.

### Consequences

Initialization scripts and migrations must have a documented
execution order.

---

## ADR-006 — Keep secrets outside version control

**Status:** Accepted and partially implemented

### Decision

Use local environment configuration for development secrets and
a version-controlled configuration template without credentials.

### Rationale

- Prevent accidental credential disclosure.
- Separate deployment configuration from source code.
- Support independent development environments.
- Simplify future secret management integration.

### Consequences

New environments require explicit secret configuration.

---

## ADR-007 — Use idempotent infrastructure provisioning

**Status:** Accepted and partially implemented

### Decision

Design initialization scripts to support repeated execution
without duplicate-object errors.

### Rationale

- Repeatable provisioning.
- Easier troubleshooting.
- Safer infrastructure automation.
- Reduced dependence on manual state tracking.

### Consequences

Existence checks alone do not guarantee configuration consistency.
Future improvements may include explicit configuration validation
and drift detection.

---

## ADR-008 — Initially withhold DELETE from the runtime application

**Status:** Accepted, pending implementation

### Decision

Do not grant the ordinary application role permission to delete
application records until a concrete requirement has been
established.

### Rationale

- Protect historical activity data.
- Reduce the impact of accidental deletion.
- Encourage intentional data lifecycle design.

### Consequences

Future deletion, retention and correction workflows will need
explicit authorization and implementation.

---

## ADR-009 — Use the migration role as application object owner

**Status:** Accepted, pending implementation

### Decision

The database migration role should own the application schema
and its application objects.

### Rationale

- Avoid application ownership of database structures.
- Avoid superuser-owned application tables.
- Maintain consistent object ownership.
- Centralize structural changes through migrations.

### Consequences

Migrations must execute under the appropriate database role, and
default privileges must be configured accordingly.

---

# 19. Implementation progress

## Phase 1 — Development infrastructure

- [x] Establish project repository.
- [x] Configure Git exclusions.
- [x] Configure Podman.
- [x] Configure Compose infrastructure.
- [x] Configure PostgreSQL container.
- [x] Initialize the application database.
- [x] Establish administrative database access.
- [x] Inspect PostgreSQL infrastructure.

## Phase 2 — Database provisioning

- [x] Design database role architecture.
- [x] Establish initialization directory.
- [x] Create initialization script files.
- [x] Implement `01_roles.sql`.
- [x] Create `garmin_migrator`.
- [x] Create `garmin_app`.
- [x] Create `garmin_readonly`.
- [x] Verify database role existence.
- [x] Verify role attributes.
- [ ] Record successful repeat-execution test.
- [ ] Complete password provisioning.
- [ ] Implement `02_schemas.sql`.
- [ ] Implement `03_privileges.sql`.
- [ ] Implement `04_search_path.sql`.
- [ ] Verify effective role permissions.

## Phase 3 — Authentication and configuration

- [x] Inspect PostgreSQL authentication rules.
- [x] Understand local trust authentication.
- [x] Identify SCRAM-SHA-256 host authentication rule.
- [x] Verify Git exclusion of `.env`.
- [x] Verify `.env` is not currently tracked.
- [x] Inspect existing environment variable names.
- [x] Design role-specific environment variables.
- [ ] Create or update `.env.example`.
- [ ] Extend `.env` with role-specific configuration.
- [ ] Restrict `.env` filesystem permissions.
- [ ] Verify `password_encryption`.
- [ ] Generate independent database passwords.
- [ ] Assign passwords to PostgreSQL roles.
- [ ] Verify password-based authentication.
- [ ] Verify authentication failure with invalid credentials.

## Phase 4 — Python database connectivity

- [ ] Finalize Python project configuration.
- [ ] Configure dependency management.
- [ ] Implement application settings.
- [ ] Configure PostgreSQL Python driver.
- [ ] Configure SQLAlchemy.
- [ ] Implement database connection management.
- [ ] Implement transaction management.
- [ ] Test application database connectivity.

## Phase 5 — Database migrations

- [ ] Install and configure Alembic.
- [ ] Configure migration credentials.
- [ ] Configure application schema handling.
- [ ] Configure migration metadata.
- [ ] Implement initial migration.
- [ ] Verify upgrade behavior.
- [ ] Test database object ownership.
- [ ] Verify default privileges.

## Phase 6 — Data modeling

- [ ] Identify Garmin data sources.
- [ ] Define data requirements.
- [ ] Design entity relationships.
- [ ] Define primary keys.
- [ ] Define foreign keys.
- [ ] Define uniqueness constraints.
- [ ] Define indexes.
- [ ] Define time zone strategy.
- [ ] Define measurement unit conventions.
- [ ] Implement initial application tables.

## Phase 7 — Data ingestion

- [ ] Implement Garmin integration.
- [ ] Implement activity retrieval.
- [ ] Implement data validation.
- [ ] Implement data normalization.
- [ ] Implement persistence.
- [ ] Implement duplicate prevention.
- [ ] Implement incremental synchronization.
- [ ] Implement error handling.
- [ ] Implement ingestion tracking.

## Phase 8 — Analytics

- [ ] Define analytical requirements.
- [ ] Implement activity summaries.
- [ ] Implement historical comparisons.
- [ ] Implement performance metrics.
- [ ] Implement training analysis.
- [ ] Evaluate visualization technologies.
- [ ] Implement reporting.

## Phase 9 — Quality and operational readiness

- [ ] Implement automated unit tests.
- [ ] Implement integration tests.
- [ ] Implement database permission tests.
- [ ] Implement structured logging.
- [ ] Configure code quality checks.
- [ ] Configure continuous integration.
- [ ] Design backup strategy.
- [ ] Test database recovery.
- [ ] Review network exposure.
- [ ] Review authentication configuration.
- [ ] Review application security.
- [ ] Evaluate deployment architecture.

---

# 20. Development roadmap

```mermaid
flowchart TD
    A[Development Environment]
    B[Container Infrastructure]
    C[Database Initialization]
    D[Database Roles]
    E[Password and Secret Management]
    F[Schema and Ownership]
    G[Database Permissions]
    H[Search Paths]
    I[Permission Testing]
    J[Python Connectivity]
    K[SQLAlchemy]
    L[Alembic Migrations]
    M[Data Modeling]
    N[Garmin Integration]
    O[Data Ingestion]
    P[Analytics]
    Q[Visualization and APIs]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q

    style A fill:#238636,color:#ffffff
    style B fill:#238636,color:#ffffff
    style C fill:#238636,color:#ffffff
    style D fill:#238636,color:#ffffff
    style E fill:#d29922,color:#000000
```

## Roadmap legend

- Green: implemented.
- Yellow: current development stage.
- Default: planned development.

---

# 21. Current checkpoint

## Checkpoint 001 — Database role provisioning

**Date:** 2026-12-28

**Current stage:** Step 6.5 — Password and secret management.

## 21.1 Completed work

The PostgreSQL infrastructure is operational.

The application database `garmin_pulse` exists.

The following roles exist and have been verified:

```text
garmin_admin
garmin_migrator
garmin_app
garmin_readonly
```

The role initialization script is implemented and has successfully
created the three non-administrative roles.

PostgreSQL authentication rules have been inspected.

The local `.env` file has been confirmed as ignored and currently
untracked by Git.

The existing environment configuration has been reviewed.

## 21.2 Outstanding work

The following have not yet been confirmed as completed:

- Role initialization repeat-execution test.
- `.env.example` creation or update.
- Addition of role-specific environment variables.
- Restriction of `.env` filesystem permissions.
- Verification of password storage configuration.
- Password assignment for the three new roles.
- Password-based authentication testing.
- Dedicated schema creation.
- Application schema ownership.
- Object and default privileges.
- Role-specific search paths.
- Effective permission testing.

## 21.3 Known current database configuration

```text
PostgreSQL Cluster
│
├── garmin_admin          Superuser
├── garmin_migrator       Login, restricted attributes
├── garmin_app            Login, restricted attributes
├── garmin_readonly       Login, restricted attributes
│
└── garmin_pulse
    ├── pg_catalog
    ├── information_schema
    ├── public
    └── garmin            Not yet created
```

The newly created roles currently have identical explicitly
configured role attributes.

Their intended functional differences will be established through
ownership and privileges.

## 21.4 Next development session

Resume at:

> Step 6.5 — Password and secret management.

### Task 1 — Verify password storage configuration

```bash
podman compose exec postgres \
  psql -U garmin_admin \
  -d garmin_pulse \
  -c "SHOW password_encryption;"
```

### Task 2 — Complete environment configuration

Create or update:

```text
.env.example
```

Extend the local `.env` with:

```dotenv
GARMIN_MIGRATOR_USER=garmin_migrator
GARMIN_MIGRATOR_PASSWORD=

GARMIN_APP_USER=garmin_app
GARMIN_APP_PASSWORD=

GARMIN_READONLY_USER=garmin_readonly
GARMIN_READONLY_PASSWORD=
```

Preserve existing infrastructure configuration.

### Task 3 — Restrict environment file permissions

```bash
chmod 600 .env
```

### Task 4 — Verify configuration

```bash
ls -l .env .env.example

git status --short

grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env | cut -d '=' -f 1
```

### Task 5 — Complete database password provisioning

- Generate independent passwords.
- Store them securely.
- Assign them interactively.
- Test authentication using an actual password-based connection.

### Task 6 — Continue database provisioning

Implement the remaining scripts in sequence:

```text
02_schemas.sql
03_privileges.sql
04_search_path.sql
```

### Task 7 — Verify database security

Test:

- Successful application data access.
- Rejection of unauthorized structural changes.
- Read-only reporting behavior.
- Migration ownership.
- Default privileges for newly created objects.
- Schema resolution.

## 21.5 Important continuity notes

- Do not recreate the existing PostgreSQL database.
- Do not delete persistent database volumes.
- Do not unnecessarily change the administrative password.
- Preserve the existing Compose configuration.
- Keep passwords out of initialization scripts.
- Do not use `garmin_admin` as the application runtime account.
- Continue implementation incrementally.
- Verify each step before progressing.
- Update this document as implementation decisions evolve.

---

# 22. Engineering glossary

| Term | Definition |
|---|---|
| API | Application Programming Interface |
| Authentication | Verification of an identity |
| Authorization | Determination of permitted operations |
| Cluster | Collection of databases managed by a PostgreSQL server instance |
| Container | Isolated application execution environment |
| Database | Logical collection of schemas and database objects |
| DDL | Data Definition Language |
| DML | Data Manipulation Language |
| DCL | Data Control Language |
| ETL | Extract, Transform, Load |
| HBA | Host-Based Authentication |
| IaC | Infrastructure as Code |
| Idempotency | Repeated execution producing the same intended state |
| Index | Database structure used to improve access to data |
| Migration | Version-controlled change to a database schema |
| ORM | Object-Relational Mapping |
| Ownership | Database object control associated with its owner |
| PL/pgSQL | PostgreSQL procedural language |
| PoLP | Principle of Least Privilege |
| Privilege | Permission to perform a database operation |
| RLS | Row-Level Security |
| Role | PostgreSQL identity or permission grouping |
| Schema | Namespace for database objects |
| SCRAM | Salted Challenge Response Authentication Mechanism |
| Search path | Ordered schema resolution configuration |
| SQL | Structured Query Language |
| Transaction | Logical unit of database work |
| Volume | Persistent storage associated with container infrastructure |
| ADR | Architecture Decision Record |

---

# Document maintenance

This is a living architecture document.

It should be updated whenever:

- A major component is implemented.
- A database structure changes.
- An architectural decision is made.
- An infrastructure dependency changes.
- A security configuration changes.
- A development milestone is completed.
- A new development checkpoint is established.

Documented architecture must distinguish between intended design
and verified implementation.

---

# Revision history

| Version | Date | Description |
|---|---|---|
| 0.1.0 | 2026-12-28 | Initial architecture documentation, infrastructure design, database role provisioning, authentication review and development roadmap |

---

*Garmin Pulse — Architecture and Implementation*