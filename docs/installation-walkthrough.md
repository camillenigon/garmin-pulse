# Garmin Pulse — Understanding the installation

> What actually happens when you execute `./install.sh`?

This document takes you behind the scenes of the Garmin Pulse
installation process.

Rather than simply telling you which commands to execute, it explains
what those commands do, why they are necessary, which components are
involved and what the resulting environment looks like.

You do not need previous experience with Python, PostgreSQL, containers
or database administration to follow this walkthrough.

For practical installation instructions, see the
[Installation guide](installation/guide.md).

---

## Table of contents

1. [The big picture](#1-the-big-picture)
2. [Understanding the technologies](#2-understanding-the-technologies)
3. [Files involved in the installation](#3-files-involved-in-the-installation)
4. [Complete execution flow](#4-complete-execution-flow)
5. [Starting the installation script](#5-starting-the-installation-script)
6. [Installing Python dependencies](#6-installing-python-dependencies)
7. [Understanding the Garmin command](#7-understanding-the-garmin-command)
8. [Checking prerequisites](#8-checking-prerequisites)
9. [Initializing the database](#9-initializing-the-database)
10. [Creating private configuration](#10-creating-private-configuration)
11. [Selecting the container engine](#11-selecting-the-container-engine)
12. [Generating database credentials](#12-generating-database-credentials)
13. [Creating persistent storage](#13-creating-persistent-storage)
14. [Creating the PostgreSQL container](#14-creating-the-postgresql-container)
15. [Waiting for PostgreSQL](#15-waiting-for-postgresql)
16. [Understanding database migrations](#16-understanding-database-migrations)
17. [Migration 001 — Foundation](#17-migration-001--foundation)
18. [Migration 002 — Raw storage](#18-migration-002--raw-storage)
19. [Migration 003 — Core views](#19-migration-003--core-views)
20. [Migration 004 — Daily analytics](#20-migration-004--daily-analytics)
21. [Verifying the database](#21-verifying-the-database)
22. [Understanding database status](#22-understanding-database-status)
23. [Installation completion](#23-installation-completion)
24. [What happens when you reinstall](#24-what-happens-when-you-reinstall)
25. [Installation versus ingestion](#25-installation-versus-ingestion)
26. [Where your data lives](#26-where-your-data-lives)
27. [Function reference](#27-function-reference)
28. [Useful commands](#28-useful-commands)
29. [Frequently asked questions](#29-frequently-asked-questions)
30. [Glossary](#30-glossary)

---

# 1. The big picture

When you execute:

```bash
./install.sh
```

Garmin Pulse prepares the local infrastructure required to store,
process and analyze your Garmin measurements.

The installation can be understood as four main operations.

| Step | Operation | Purpose |
|---|---|---|
| 1 | Install dependencies | Prepare the Python application |
| 2 | Check prerequisites | Verify the local environment |
| 3 | Initialize PostgreSQL | Prepare the database |
| 4 | Check database status | Confirm installation results |

Installation and data ingestion are separate operations.

Installing Garmin Pulse does not mean that your activities, sleep,
stress or heart rate measurements have already been downloaded.

## A simple analogy

Imagine that Garmin Pulse is a personal library.

| Garmin Pulse operation | Library equivalent |
|---|---|
| Install dependencies | Purchase equipment |
| Check prerequisites | Inspect the building |
| Start PostgreSQL | Open the library |
| Create persistent storage | Install permanent storage rooms |
| Create schemas | Organize departments |
| Create tables | Install bookshelves |
| Create views | Create searchable catalogues |
| Configure permissions | Distribute access cards |
| Import Garmin data | Place books on the shelves |

After installation, the library is operational.

However, the shelves are still empty until you import your
measurements.

## Installation overview

```mermaid
flowchart TD
    A["./install.sh"] --> B["Prepare Python environment"]
    B --> C["Check prerequisites"]
    C --> D["Prepare private configuration"]
    D --> E["Prepare persistent storage"]
    E --> F["Start PostgreSQL"]
    F --> G["Apply database migrations"]
    G --> H["Verify database"]
    H --> I["Display database status"]
    I --> J["Installation complete"]
```

---

# 2. Understanding the technologies

Garmin Pulse combines several technologies.

Each technology has a specific responsibility.

| Technology | Responsibility |
|---|---|
| Bash | Executes installation and launcher scripts |
| Python | Implements application logic |
| uv | Manages Python environments and dependencies |
| Podman | Runs containers |
| Docker | Alternative container runtime |
| PostgreSQL | Stores and processes measurements |
| psycopg | Connects Python to PostgreSQL |
| SQL | Defines, transforms and queries data |
| JSON | Represents structured Garmin information |
| Git | Maintains application source history |

## How everything fits together

```mermaid
flowchart TD
    A["Terminal"] --> B["Bash launcher"]
    B --> C["uv"]
    C --> D["Python application"]
    D --> E["Container management"]
    D --> F["psycopg"]
    E --> G["Podman or Docker"]
    G --> H["PostgreSQL"]
    F --> H
    H --> I["Persistent storage"]
```

Python coordinates application operations.

The container engine runs PostgreSQL.

PostgreSQL stores and processes your measurements.

SQL defines how those measurements can be organized and analyzed.

---

# 3. Files involved in the installation

The complete installation is not implemented inside a single file.

Responsibilities are distributed across different components.

```text
garmin-pulse/
│
├── install.sh
├── garmin
├── pyproject.toml
├── uv.lock
├── .python-version
│
├── src/
│   └── garmin_pulse/
│       ├── cli.py
│       ├── doctor.py
│       ├── runtime.py
│       └── core/
│           └── config.py
│
├── database/
│   └── migrations/
│       ├── 001_foundation.sql
│       ├── 002_raw_storage.sql
│       ├── 003_core_views.sql
│       └── 004_daily_analytics.sql
│
├── .venv/
└── .local/
```

## Responsibilities

| File | Responsibility |
|---|---|
| [install.sh](../install.sh) | Coordinates installation |
| [garmin](../garmin) | Launches the application |
| [pyproject.toml](../pyproject.toml) | Defines the Python project |
| [uv.lock](../uv.lock) | Records resolved dependencies |
| [cli.py](../src/garmin_pulse/cli.py) | Routes commands |
| [doctor.py](../src/garmin_pulse/doctor.py) | Checks prerequisites |
| [runtime.py](../src/garmin_pulse/runtime.py) | Manages database infrastructure |
| [config.py](../src/garmin_pulse/core/config.py) | Manages configuration |
| [migrations](../database/migrations/) | Defines database structure |

The important distinction is that `install.sh` coordinates the
installation, while the Python modules implement much of the
application and infrastructure logic.

---

# 4. Complete execution flow

The following tree provides a simplified map of the installation.

It is intended as a guide for navigating the implementation rather
than a literal trace of every Python instruction.

```text
./install.sh
│
├── Prepare Bash execution
├── Determine project directory
├── Check required executables
│
├── Step 1: uv sync --locked
│   ├── Read pyproject.toml
│   ├── Validate uv.lock
│   ├── Prepare virtual environment
│   └── Install dependencies
│
├── Step 2: ./garmin doctor
│   └── cli.main()
│       └── doctor()
│           └── tool_version()
│
├── Step 3: ./garmin db init
│   └── cli.main()
│       └── database_command()
│           └── initialize()
│               │
│               ├── Prepare configuration
│               ├── Load or generate installation state
│               ├── Select container engine
│               ├── Validate existing resources
│               ├── Prepare persistent storage
│               ├── Start PostgreSQL
│               │
│               ├── wait_ready()
│               │   └── connect()
│               │
│               ├── migrate()
│               │   ├── migrations()
│               │   ├── 001_foundation.sql
│               │   ├── 002_raw_storage.sql
│               │   ├── 003_core_views.sql
│               │   └── 004_daily_analytics.sql
│               │
│               └── verify()
│
├── Step 4: ./garmin db status
│   └── cli.main()
│       └── database_command()
│           └── status()
│
└── Installation complete
```

The following sections explain these operations individually.

---

# 5. Starting the installation script

**Source:** [install.sh](../install.sh)

The installation starts when you execute:

```bash
./install.sh
```

The `./` instructs your terminal to execute a file located in the
current directory.

## 5.1. Selecting the interpreter

```bash
#!/usr/bin/env bash
```

This line is known as a shebang.

It tells the operating system to execute the script using Bash.

Your interactive terminal may use Zsh while the installation script
itself runs under Bash.

## 5.2. Strict execution

```bash
set -euo pipefail
```

These Bash options help detect unexpected failures.

| Option | Meaning |
|---|---|
| `-e` | Stop on unhandled command failures |
| `-u` | Treat unset variables as errors |
| `pipefail` | Detect failures in command pipelines |

For example, if dependency installation fails, the installer should
not proceed as if everything succeeded.

Stopping execution does not automatically undo earlier operations.

## 5.3. Private file permissions

```bash
umask 077
```

This establishes restrictive default permissions for newly created
files and directories.

| Resource | Typical permissions |
|---|---|
| Private file | `600` |
| Private directory | `700` |

This matters because the installation generates private database
configuration.

## 5.4. Finding the project directory

The installer determines its project location so that relative paths
resolve correctly.

Examples include:

```text
./garmin
pyproject.toml
database/migrations/
```

---

# 6. Installing Python dependencies

**Installation step:** 1 of 4

```bash
uv sync --locked
```

## 6.1. What is uv?

uv manages Python projects, environments and dependencies.

Instead of asking you to manually install every Python package,
Garmin Pulse describes its requirements in project configuration files.

## 6.2. What is a dependency?

A dependency is an external library that an application uses to
perform a particular task.

For example, communicating with PostgreSQL requires a database
connector such as `psycopg`.

## 6.3. What is a lockfile?

The dependency lockfile records resolved package versions.

```text
pyproject.toml
    │
    ├── Application dependencies
    ├── Development dependencies
    └── Python requirements
            │
            ▼
         uv.lock
            │
            ▼
      uv sync --locked
            │
            ▼
          .venv/
```

The `--locked` option requires the existing lockfile to be consistent
with the project configuration.

This helps make installations reproducible.

## 6.4. The virtual environment

A typical Python virtual environment looks like this:

```text
.venv/
├── bin/
│   ├── python
│   └── garmin
└── lib/
    └── python<version>/
        └── site-packages/
```

The virtual environment isolates Garmin Pulse dependencies from other
Python projects on your computer.

It does not contain your PostgreSQL measurement database.

## 6.5. Application entry point

The Python application is exposed through a command-line entry point.

Conceptually:

```toml
[project.scripts]
garmin = "garmin_pulse.cli:main"
```

This associates the installed command with the Python function:

```python
garmin_pulse.cli.main()
```

## Result

| Resource | State |
|---|---|
| Python environment | Ready |
| Python dependencies | Installed |
| Application entry point | Available |
| Database initialization | Not performed by this step |
| Garmin ingestion | Not performed |

---

# 7. Understanding the Garmin command

**Source:** [garmin](../garmin)

Consider the following command:

```bash
./garmin db status
```

There are two different executable layers involved.

```text
garmin-pulse/
│
├── garmin
│   └── Repository Bash launcher
│
└── .venv/
    └── bin/
        └── garmin
            └── Python entry point
```

## 7.1. The Bash launcher

The launcher forwards your arguments to the Python environment.

Its central operation can be understood as:

```bash
exec uv run --locked garmin "$@"
```

| Component | Purpose |
|---|---|
| `exec` | Replace the launcher process |
| `uv run` | Execute within the Python environment |
| `--locked` | Require the dependency lockfile |
| `garmin` | Launch the application |
| `"$@"` | Forward the original arguments |

## 7.2. Entering Python

```text
Terminal
    │
    ▼
./garmin db status
    │
    ▼
Bash launcher
    │
    ▼
uv run --locked garmin db status
    │
    ▼
cli.main()
    │
    ▼
database_command()
    │
    ▼
status()
```

## 7.3. Command dispatching

The CLI behaves like a receptionist.

It receives your request, determines what you want and directs the
request to the appropriate implementation.

| Command | Responsibility |
|---|---|
| `./garmin doctor` | Environment diagnostics |
| `./garmin configure` | Garmin configuration |
| `./garmin db init` | Database provisioning |
| `./garmin db status` | Database inventory |
| `./garmin db verify` | Database verification |
| `./garmin import activities` | Activity ingestion |
| `./garmin import history` | Historical ingestion |
| `./garmin sync` | Recent synchronization |

---

# 8. Checking prerequisites

**Installation step:** 2 of 4

**Source:** [doctor.py](../src/garmin_pulse/doctor.py)

```bash
./garmin doctor
```

This command examines the local application environment.

## 8.1. Execution flow

```text
./garmin doctor
    │
    ▼
cli.main()
    │
    ▼
doctor()
    │
    └── tool_version()
        ├── Git
        ├── uv
        ├── Podman
        └── Docker
```

## 8.2. What is checked?

Environment diagnostics can include:

- Operating system.
- Processor architecture.
- Python version.
- Application version.
- Git availability.
- uv availability.
- Container runtime availability.

The version helper performs operations comparable to:

```bash
git --version
uv --version
podman --version
docker --version
```

## 8.3. Doctor versus database verification

| Question | Command |
|---|---|
| Is the application environment ready? | `./garmin doctor` |
| Is PostgreSQL running? | `./garmin db status` |
| Are expected database objects present? | `./garmin db verify` |
| Which datasets have been imported? | `./garmin coverage` |

A successful prerequisite check does not necessarily mean that
PostgreSQL is already running.

---

# 9. Initializing the database

**Installation step:** 3 of 4

**Source:** [runtime.py](../src/garmin_pulse/runtime.py)

```bash
./garmin db init
```

This is the main infrastructure provisioning operation.

## 9.1. Execution flow

```text
./garmin db init
    │
    ▼
cli.main()
    │
    ▼
database_command()
    │
    ▼
initialize()
```

## 9.2. Responsibilities of initialize()

The initialization function coordinates:

1. Preparing private configuration.
2. Loading or generating installation state.
3. Selecting the container engine.
4. Validating existing resources.
5. Preparing persistent storage.
6. Creating or starting PostgreSQL.
7. Waiting for database availability.
8. Applying database migrations.
9. Verifying the resulting database.

```mermaid
flowchart TD
    A["initialize()"] --> B["Prepare configuration"]
    B --> C{"Existing installation?"}
    C -->|Yes| D["Load existing state"]
    C -->|No| E["Generate new state"]
    D --> F["Validate resources"]
    E --> F
    F --> G["Prepare volume"]
    G --> H["Start PostgreSQL"]
    H --> I["wait_ready()"]
    I --> J["migrate()"]
    J --> K["verify()"]
```

---

# 10. Creating private configuration

**Sources:**

- [config.py](../src/garmin_pulse/core/config.py)
- [runtime.py](../src/garmin_pulse/runtime.py)

The application separates private installation configuration from
application source code.

A configured installation may contain:

```text
.local/
├── database.json
└── garmin.key
```

| File | Purpose |
|---|---|
| `database.json` | Database configuration and credentials |
| `garmin.key` | Garmin API configuration |

The Garmin API key is configured separately from PostgreSQL.

## 10.1. Detecting an existing installation

```mermaid
flowchart TD
    A["Check local configuration"] --> B{"Existing state?"}
    B -->|Yes| C["Load configuration"]
    B -->|No| D["Generate configuration"]
    C --> E["Reuse installation identity"]
    D --> F["Create installation identity"]
    E --> G["Continue provisioning"]
    F --> G
```

## 10.2. Why remember installation state?

Without persistent configuration, the application would not know
which credentials, database port or container resources belong to
your installation.

This is why `.local/` should not be treated as a disposable cache.

> [!WARNING]
> Never publish database credentials, Garmin API keys, authentication
> tokens or private configuration files.

---

# 11. Selecting the container engine

Garmin Pulse runs PostgreSQL inside a container.

The container engine is responsible for creating, starting, stopping
and inspecting that container.

## 11.1. Podman and Docker

| Component | Responsibility |
|---|---|
| Podman | Container management |
| Docker | Alternative container management |
| PostgreSQL | Database server |

The container engine and the database server are separate components.

## 11.2. Checking engine availability

For Podman, an operational check is comparable to:

```bash
podman info
```

Checking that `podman --version` works is not sufficient to establish
that the underlying runtime is operational.

On macOS, the associated virtual machine must also be available.

## 11.3. Inspecting existing resources

Examples of resource inspection commands include:

```bash
podman container inspect garmin-pulse-db
```

```bash
podman volume inspect garmin-pulse-db-data
```

Inspection helps determine whether resources exist and can be reused.

> [!NOTE]
> Container inspection output can contain private configuration.
> Review and redact it before sharing.

---

# 12. Generating database credentials

PostgreSQL requires credentials before applications can connect.

These credentials are separate from your Garmin API credentials.

## 12.1. Default database connection

```text
Host:      127.0.0.1
Port:      55432
Database:  garmin_pulse
```

## 12.2. Database roles

Different responsibilities are assigned to different database roles.

| Role | Responsibility |
|---|---|
| `garmin_admin` | Database administration |
| `garmin_migrator` | Database object management |
| `garmin_app` | Application operations |
| `garmin_readonly` | Reporting and analytical queries |

## 12.3. Why use several database roles?

Imagine an organization in which every employee receives the keys to
every room.

A receptionist could access the server room.

A visitor could modify financial records.

A reporting application could delete imported measurements.

Separating database roles reduces unnecessary privileges.

## 12.4. Private configuration example

The following example illustrates the information that an installation
state file can contain.

```json
{
  "engine": "podman",
  "instance": "<installation-identifier>",
  "port": 55432,
  "admin_password": "<generated-password>",
  "migrator_password": "<generated-password>",
  "app_password": "<generated-password>",
  "readonly_password": "<generated-password>"
}
```

These values are placeholders.

Never replace documentation placeholders with real credentials.

---

# 13. Creating persistent storage

PostgreSQL needs a permanent location to store database files.

Garmin Pulse uses a named container volume.

```text
garmin-pulse-db-data
```

## 13.1. Container versus volume

A container runs the software.

A volume stores the persistent information.

```text
Container runtime
│
├── Container: garmin-pulse-db
│   └── PostgreSQL server
│
└── Volume: garmin-pulse-db-data
    ├── Tables
    ├── Indexes
    ├── Database metadata
    └── Transaction logs
```

## 13.2. A simple analogy

Imagine a computer connected to an external hard drive.

The computer provides processing power.

The hard drive contains the information you want to preserve.

Replacing the computer does not necessarily require replacing the
hard drive.

Similarly, a compatible PostgreSQL container can use an existing
database volume.

## 13.3. Resource lifecycle

| Operation | Expected impact on data |
|---|---|
| Stop container | Data remains in volume |
| Start container | Existing data becomes accessible |
| Restart container | Data remains in volume |
| Recreate compatible container | Data can be reused if volume is preserved |
| Delete database volume | Stored database files can be lost |

> [!WARNING]
> A persistent volume is not a backup.
>
> Keep independent, protected database backups.

---

# 14. Creating the PostgreSQL container

The PostgreSQL server runs inside a managed container.

## 14.1. Infrastructure overview

| Setting | Default described configuration |
|---|---|
| PostgreSQL major version | 18 |
| Container | `garmin-pulse-db` |
| Volume | `garmin-pulse-db-data` |
| Database | `garmin_pulse` |
| Host address | `127.0.0.1` |
| Host port | `55432` |
| Internal PostgreSQL port | `5432` |

## 14.2. Understanding port mapping

PostgreSQL listens internally on port `5432`.

The container engine exposes that service to your computer on a
different local port.

```text
Your computer
│
├── Garmin Pulse
│       │
│       ▼
│   127.0.0.1:55432
│       │
│       ▼
└── Container runtime
    │
    └── garmin-pulse-db
        │
        ├── PostgreSQL:5432
        │
        └── garmin-pulse-db-data
```

The address `127.0.0.1` represents your local loopback interface.

## 14.3. Why use a different host port?

Using port `55432` reduces the likelihood of conflicting with another
local PostgreSQL installation already using port `5432`.

## 14.4. Running in the background

Once started, the PostgreSQL container can continue running after you
close your terminal.

The underlying container runtime must remain operational.

---

# 15. Waiting for PostgreSQL

Starting a container and having an operational database are different
things.

PostgreSQL requires time to initialize its storage and prepare to
accept connections.

## 15.1. Function: wait_ready()

Conceptually, database readiness follows this process:

```mermaid
flowchart TD
    A["Attempt database connection"] --> B["Execute SELECT 1"]
    B --> C{"Successful?"}
    C -->|Yes| D["Continue installation"]
    C -->|No| E{"Retry limit reached?"}
    E -->|No| F["Wait briefly"]
    F --> A
    E -->|Yes| G["Report failure"]
```

## 15.2. Why SELECT 1?

```sql
SELECT 1;
```

Expected result:

```text
1
```

This query does not require any application tables.

It demonstrates that PostgreSQL can accept a connection and execute
a basic SQL statement.

Once this succeeds, the application can begin preparing its database
structure.

---

# 16. Understanding database migrations

**Source:** [Database migrations](../database/migrations/)

A database migration is a version-controlled change to the database
structure.

```text
database/migrations/
├── 001_foundation.sql
├── 002_raw_storage.sql
├── 003_core_views.sql
└── 004_daily_analytics.sql
```

## 16.1. Why use migrations?

Over time, Garmin Pulse may introduce:

- New measurement types.
- Additional tables.
- New analytical views.
- Additional indexes.
- Improved database constraints.

Migrations allow these changes to be introduced in a controlled order.

## 16.2. Migration discovery

The migration discovery process identifies SQL migration files and
their execution order.

Migration checksums help detect changes to previously applied SQL.

## 16.3. Migration execution

```mermaid
flowchart TD
    A["Discover migrations"] --> B["Read migration history"]
    B --> C["Validate migration checksums"]
    C --> D{"Pending migrations?"}
    D -->|Yes| E["Execute next migration"]
    E --> F["Record successful migration"]
    F --> D
    D -->|No| G["Database structure ready"]
```

## 16.4. Migration history

Applied migrations are tracked in:

```text
meta.schema_migrations
```

Migration history typically describes:

| Information | Purpose |
|---|---|
| Version | Migration sequence |
| Filename | SQL source file |
| Checksum | Content fingerprint |
| Application time | When the migration was applied |
| Executing role | Who applied the migration |
| Execution duration | How long execution took |

Inspect migration history with:

```bash
./garmin db migrations
```

## 16.5. Why should applied migrations remain unchanged?

Suppose migration `002_raw_storage.sql` has already been applied.

Editing its contents changes its checksum and can create a mismatch
between the source code and the existing database.

Introduce subsequent changes through a new migration instead.

---

# 17. Migration 001 — Foundation

**Source:**
[001_foundation.sql](../database/migrations/001_foundation.sql)

The foundation migration establishes the organizational structure of
the database.

## 17.1. Database schemas

A PostgreSQL schema is a logical namespace inside a database.

Think of schemas as departments within a company.

```text
garmin_pulse
│
├── meta
├── raw
├── core
├── analytics
└── ops
```

| Schema | Responsibility |
|---|---|
| `meta` | Metadata and migration history |
| `raw` | Original imported information |
| `core` | Structured measurements |
| `analytics` | Reporting and derived measurements |
| `ops` | Operational monitoring |

## 17.2. Why separate these responsibilities?

Separating schemas makes data transformations easier to understand.

```text
Original Garmin information
            │
            ▼
           raw
            │
            ▼
          core
            │
            ▼
        analytics
```

The original information is kept separate from the way it is
presented to reporting applications.

## 17.3. Permissions

The foundation layer establishes the database permission model.

An ingestion application needs different privileges from a reporting
application or database administrator.

---

# 18. Migration 002 — Raw storage

**Source:**
[002_raw_storage.sql](../database/migrations/002_raw_storage.sql)

The second migration creates physical storage for imported information.

```text
raw
│
├── activity_summaries
├── garmin_responses
├── activity_files
└── ingestion_checkpoints
```

These tables are initially empty on a fresh installation.

## 18.1. raw.activity_summaries

Stores Garmin activity summaries.

Example:

| Measurement | Example |
|---|---|
| Activity | Morning Run |
| Type | Running |
| Distance | 10 km |
| Duration | 55 minutes |
| Average heart rate | 148 bpm |
| Calories | 650 |

An activity identifier allows an existing activity to be recognized
during subsequent imports.

The original summary can be preserved as structured JSON information.

## 18.2. raw.garmin_responses

Stores additional Garmin dataset responses.

Examples include:

- Daily wellness.
- Sleep.
- Heart rate.
- Stress.
- Heart rate variability.

A single response may contain several measurements.

This means that the number of stored responses is not necessarily
equal to the number of individual measurements.

## 18.3. raw.activity_files

Provides storage for activity archives.

An activity archive may contain a FIT recording with detailed
measurements captured during an activity.

Illustrative example:

| Time | Heart rate | Speed | Cadence |
|---|---:|---:|---:|
| 08:00:00 | 102 bpm | 0 km/h | 0 |
| 08:00:01 | 105 bpm | 4 km/h | 110 |
| 08:00:02 | 108 bpm | 7 km/h | 154 |
| 08:00:03 | 112 bpm | 9 km/h | 165 |

The actual contents depend on the device and recording settings.

Creating this table does not automatically download activity archives.

## 18.4. raw.ingestion_checkpoints

Stores information about ingestion progress.

Imagine importing ten years of historical measurements.

If the process stops halfway through, the application needs a way to
understand which requests have already been processed.

Checkpoints provide this information.

| Example outcome | Meaning |
|---|---|
| `success` | Request completed successfully |
| `empty` | No measurements returned |
| `unavailable` | Requested information unavailable |
| `failed` | Request failed |

A checkpoint represents an ingestion operation, not necessarily a
stored measurement.

## 18.5. Understanding JSONB

Garmin responses are structured JSON documents.

PostgreSQL provides a data type called `JSONB` for storing structured
JSON information.

Example:

```json
{
  "calendarDate": "2025-01-15",
  "totalSteps": 12540,
  "restingHeartRate": 52
}
```

Preserving structured responses allows additional fields to be
extracted later without necessarily repeating the original request.

JSONB preserves structured information, but not necessarily the exact
original formatting or key ordering.

---

# 19. Migration 003 — Core views

**Source:**
[003_core_views.sql](../database/migrations/003_core_views.sql)

This migration introduces SQL views that make raw Garmin information
easier to query.

## 19.1. What is a SQL view?

A SQL view is a saved query that can be queried similarly to a table.

A regular view does not maintain its own separate copy of the
underlying records.

## 19.2. Table versus view

| Property | Table | Regular view |
|---|---|---|
| Stores imported records | Yes | No |
| Contains a saved query | No | Yes |
| Can transform underlying data | Through queries | Yes |
| Requires separate ingestion | For imported records | No |
| Requires a refresh job | No | No |

## 19.3. Core measurements

```text
core
├── activities
├── daily_wellness
└── daily_sleep
```

The core layer turns structured responses into convenient database
columns.

Conceptually:

```text
Original Garmin JSON
        │
        ▼
raw.garmin_responses
        │
        ▼
Extract and convert fields
        │
        ▼
core.daily_wellness
        │
        ├── Calendar date
        ├── Steps
        ├── Resting heart rate
        └── Stress
```

## 19.4. Reporting and operational views

| View | Purpose |
|---|---|
| `analytics.activities` | Activity reporting |
| `analytics.coverage` | Dataset coverage |
| `analytics.inventory` | Database inventory |
| `ops.ingestion_status` | Ingestion monitoring |

These views make it easier to inspect the database without manually
interpreting raw JSON responses.

---

# 20. Migration 004 — Daily analytics

**Source:**
[004_daily_analytics.sql](../database/migrations/004_daily_analytics.sql)

This migration introduces higher-level analytical measurements.

```text
analytics
├── daily_health
├── monthly_health
└── measurement_coverage
```

## 20.1. Data transformation architecture

```mermaid
flowchart TD
    A["raw.activity_summaries"] --> B["core.activities"]
    B --> C["analytics.activities"]

    D["raw.garmin_responses"] --> E["core.daily_wellness"]
    D --> F["core.daily_sleep"]

    E --> G["analytics.daily_health"]
    F --> G

    G --> H["analytics.monthly_health"]
    G --> I["Health reporting"]
```

This diagram illustrates the logical relationship between data layers.

## 20.2. Querying daily measurements

A reporting query can retrieve information such as:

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

## 20.3. Why use an analytical layer?

Without an analytical layer, every reporting application would need
to understand:

- Garmin JSON structures.
- Measurement units.
- Data type conversions.
- Dataset relationships.
- Missing measurements.
- Aggregation rules.

The analytical layer centralizes these transformations.

## 20.4. Empty analytical views

A newly installed database can contain all expected analytical views
while returning no measurements.

This is normal.

The views describe how information should be presented once data
has been imported.

---

# 21. Verifying the database

**Source:** [runtime.py](../src/garmin_pulse/runtime.py)

```bash
./garmin db verify
```

Database verification checks whether the resulting database matches
the application's expectations.

## 21.1. Migration verification

The application compares migration history with available migration
definitions.

This helps detect missing or inconsistent migrations.

## 21.2. Database object verification

The initial database design includes the following principal objects.

| Schema | Object |
|---|---|
| `raw` | `activity_summaries` |
| `raw` | `garmin_responses` |
| `raw` | `activity_files` |
| `raw` | `ingestion_checkpoints` |
| `core` | `activities` |
| `core` | `daily_wellness` |
| `core` | `daily_sleep` |
| `analytics` | `activities` |
| `analytics` | `daily_health` |
| `analytics` | `monthly_health` |
| `analytics` | `coverage` |
| `analytics` | `inventory` |
| `analytics` | `measurement_coverage` |
| `ops` | `ingestion_status` |

## 21.3. Connection verification

Database verification can also establish whether expected application
roles can connect and perform their intended operations.

## 21.4. Reporting access

The reporting role should be able to query analytical information
without requiring unrestricted administrative privileges.

Database verification is not a substitute for a complete security
audit or a tested backup and recovery procedure.

---

# 22. Understanding database status

**Installation step:** 4 of 4

```bash
./garmin db status
```

This command provides an overview of database infrastructure and
stored information.

## 22.1. Example output

```text
Container: garmin-pulse-db
Engine: podman
Running: True
Host: 127.0.0.1
Port: 55432
Database: garmin_pulse
Volume: garmin-pulse-db-data
PostgreSQL: 18.x
Migration 001: 001_foundation.sql
Migration 002: 002_raw_storage.sql
Migration 003: 003_core_views.sql
Migration 004: 004_daily_analytics.sql
Activities: 0
Responses: 0
Files: 0
Checkpoints: 0
Size: ...
```

The exact version, migration list and database size may vary.

## 22.2. Understanding every line

| Output | Meaning |
|---|---|
| Container | PostgreSQL container name |
| Engine | Container runtime |
| Running | Container execution state |
| Host | Database connection address |
| Port | Local database connection port |
| Database | PostgreSQL database name |
| Volume | Persistent database storage |
| PostgreSQL | Database server version |
| Migration | Applied database structure change |
| Activities | Stored activity summaries |
| Responses | Stored dataset responses |
| Files | Stored activity archives |
| Checkpoints | Ingestion progress records |
| Size | Reported database size |

## 22.3. Where do record counts come from?

The inventory view provides a convenient way to inspect stored
information.

```sql
SELECT *
FROM analytics.inventory;
```

Conceptually, the underlying inventory includes counts such as:

```sql
SELECT COUNT(*)
FROM raw.activity_summaries;
```

```sql
SELECT COUNT(*)
FROM raw.garmin_responses;
```

```sql
SELECT COUNT(*)
FROM raw.activity_files;
```

```sql
SELECT COUNT(*)
FROM raw.ingestion_checkpoints;
```

Database size can be inspected with:

```sql
SELECT pg_size_pretty(
    pg_database_size(current_database())
);
```

Direct queries against raw storage require appropriate permissions.

## 22.4. Example after data ingestion

```text
Activities: 293
Responses: 314
Files: 0
Checkpoints: 314
Size: 9158 kB
```

| Metric | Interpretation |
|---|---|
| 293 activities | 293 activity summary records |
| 314 responses | 314 stored dataset responses |
| 0 files | No activity archives stored |
| 314 checkpoints | 314 ingestion progress records |
| 9158 kB | Reported database size |

These numbers should not be added together to calculate the number
of unique activities.

Each table represents a different type of information.

For a dataset-oriented overview, use:

```bash
./garmin coverage
```

---

# 23. Installation completion

After successful verification and status reporting, the installer
returns control to your terminal.

## What has been prepared?

| Resource | Expected state |
|---|---|
| Python environment | Ready |
| Python dependencies | Installed |
| Application | Available |
| Database configuration | Created or reused |
| Database credentials | Created or reused |
| PostgreSQL container | Running |
| Persistent database volume | Available |
| Database schemas | Available |
| Database tables | Available |
| SQL views | Available |
| Migration history | Available |

## What has not been downloaded by installation?

| Information | Downloaded by installation |
|---|---|
| Activity summaries | No |
| Activity archives | No |
| GPS recordings | No |
| Heart rate measurements | No |
| Sleep measurements | No |
| Stress measurements | No |
| Daily wellness | No |
| Historical Garmin measurements | No |

Installation prepares the infrastructure.

Ingestion supplies the measurements.

---

# 24. What happens when you reinstall

Garmin Pulse is designed to support repeated installation against a
matching existing environment.

This behavior is known as idempotency.

## 24.1. First installation

```text
./install.sh
    │
    ├── Prepare Python environment
    ├── Generate installation configuration
    ├── Create storage volume
    ├── Create PostgreSQL container
    ├── Apply database migrations
    ├── Verify database
    └── Display status
```

## 24.2. Subsequent installation

```text
./install.sh
    │
    ├── Synchronize Python environment
    ├── Load existing configuration
    ├── Validate storage volume
    ├── Validate existing container
    ├── Start container if necessary
    ├── Apply pending migrations
    ├── Verify database
    └── Display status
```

## 24.3. Expected behavior

Assuming configuration and infrastructure remain intact:

| Operation | First installation | Reinstallation |
|---|---|---|
| Synchronize dependencies | Yes | Yes |
| Check prerequisites | Yes | Yes |
| Database credentials | Generate | Reuse |
| Persistent volume | Create | Reuse |
| Container | Create | Reuse |
| Previously applied migrations | Apply | Skip |
| New migrations | Apply | Apply |
| Verify database | Yes | Yes |
| Intentionally reset measurements | No | No |
| Download Garmin information | No | No |

## 24.4. When installation may stop

Examples include:

- An unavailable container runtime.
- A stopped Podman machine.
- A conflicting container.
- Missing private configuration.
- An unrelated storage volume.
- Invalid database credentials.
- A modified previously applied migration.
- A failed SQL migration.

Stopping is preferable to silently replacing an existing database.

> [!IMPORTANT]
> Reinstallation is not a backup strategy.
>
> Create a database backup before applying schema upgrades or
> performing infrastructure maintenance.

```bash
./garmin db backup
```

---

# 25. Installation versus ingestion

Installation, ingestion and analytics are separate responsibilities.

```mermaid
flowchart LR
    A["Installation"] --> B["Ready database"]
    B --> C["Garmin configuration"]
    C --> D["Data ingestion"]
    D --> E["Raw storage"]
    E --> F["Core measurements"]
    F --> G["Analytics"]
```

## 25.1. Installation

```bash
./install.sh
```

Prepares the application and database infrastructure.

## 25.2. Garmin configuration

```bash
./garmin configure
```

Configures Garmin API access.

Garmin credentials are separate from PostgreSQL credentials.

## 25.3. Activity summary ingestion

```bash
./garmin import activities
```

Imports activity summaries into application storage.

An activity summary is not the same as an original activity recording.

## 25.4. Historical ingestion

```bash
./garmin import history --start 2024-01-01
```

Requests supported historical measurements from the specified
starting date.

Examples of dataset-specific requests include:

```bash
./garmin import history --start 2024-01-01 --dataset hrv
```

```bash
./garmin import history --start 2024-01-01 --dataset heart_rate
```

```bash
./garmin import history --start 2024-01-01 --dataset stress
```

Supported datasets and availability depend on the application,
Garmin account and recording devices.

## 25.5. Recent synchronization

```bash
./garmin sync
```

Requests recent supported measurements.

A specific period can also be requested:

```bash
./garmin sync --days 30
```

## 25.6. Dataset coverage

```bash
./garmin coverage
```

Provides information about available dataset coverage.

## 25.7. Summary

| Command | Purpose |
|---|---|
| `./install.sh` | Prepare the platform |
| `./garmin configure` | Configure Garmin access |
| `./garmin import activities` | Import activity summaries |
| `./garmin import history` | Import historical datasets |
| `./garmin sync` | Synchronize recent measurements |
| `./garmin coverage` | Inspect dataset coverage |
| `./garmin db status` | Inspect database inventory |
| `./garmin db verify` | Check database configuration |

---

# 26. Where your data lives

Understanding where information is stored is important for
maintenance, privacy and recovery.

## 26.1. Application source code

```text
garmin-pulse/
├── src/
├── scripts/
├── database/
├── docs/
├── tests/
├── install.sh
└── garmin
```

These files describe how the application works.

They can be maintained using Git.

## 26.2. Python environment

```text
.venv/
```

Contains installed Python dependencies.

It can normally be recreated from the project configuration and
dependency lockfile.

## 26.3. Private configuration

```text
.local/
```

Contains installation-specific private information, including
database credentials and Garmin API configuration when configured.

## 26.4. Garmin measurements

```text
garmin-pulse-db-data
```

The container volume contains PostgreSQL database files, including
imported measurements.

## 26.5. Storage overview

```text
Your computer
│
├── Garmin Pulse repository
│   │
│   ├── Application source code
│   ├── SQL migrations
│   ├── Documentation
│   │
│   ├── .venv/
│   │   └── Python dependencies
│   │
│   └── .local/
│       └── Private configuration
│
├── Container runtime
│   │
│   ├── PostgreSQL container
│   │
│   └── Database volume
│       ├── Activity summaries
│       ├── Garmin responses
│       ├── Activity archives
│       └── Ingestion checkpoints
│
└── Independent database backups
```

## 26.6. What should be committed to Git?

| Resource | Commit to Git |
|---|---|
| Python source code | Yes |
| SQL migrations | Yes |
| Documentation | Yes |
| Dependency configuration | Yes |
| Dependency lockfile | Yes |
| Python virtual environment | No |
| Database passwords | No |
| Garmin API key | No |
| Personal Garmin exports | No |
| Database backups | No |
| Private measurement data | No |

---

# 27. Function reference

This section provides a navigation guide for developers exploring the
installation implementation.

Function names and responsibilities may evolve between releases.
The source code remains authoritative.

## Command-line routing

| Function | Responsibility |
|---|---|
| `main()` | Parse and dispatch commands |
| `database_command()` | Route database operations |

## Environment diagnostics

| Function | Responsibility |
|---|---|
| `doctor()` | Execute prerequisite checks |
| `tool_version()` | Retrieve executable version information |

## Configuration management

| Function | Responsibility |
|---|---|
| `load_state()` | Read installation configuration |
| `private_write()` | Write private configuration files |

## Container management

| Function | Responsibility |
|---|---|
| `initialize()` | Coordinate database initialization |
| `engine_for()` | Determine the container engine |
| `run()` | Execute external commands |
| `inspect()` | Retrieve resource information |
| `owned_container()` | Validate container ownership |

## Database management

| Function | Responsibility |
|---|---|
| `connect()` | Establish database connections |
| `wait_ready()` | Wait for PostgreSQL readiness |
| `migrations()` | Discover migration definitions |
| `migrate()` | Apply pending migrations |
| `verify()` | Verify database configuration |
| `status()` | Display infrastructure and inventory |

## Source code navigation

| Module | Responsibility |
|---|---|
| [cli.py](../src/garmin_pulse/cli.py) | Command-line routing |
| [doctor.py](../src/garmin_pulse/doctor.py) | Diagnostics |
| [runtime.py](../src/garmin_pulse/runtime.py) | Database infrastructure |
| [config.py](../src/garmin_pulse/core/config.py) | Configuration |

---

# 28. Useful commands

## Installation and diagnostics

| Command | Purpose |
|---|---|
| `./install.sh` | Prepare the local environment |
| `./garmin --version` | Display application version |
| `./garmin --help` | Display available commands |
| `./garmin doctor` | Check prerequisites |

## Database administration

| Command | Purpose |
|---|---|
| `./garmin db init` | Initialize infrastructure |
| `./garmin db start` | Start PostgreSQL |
| `./garmin db stop` | Stop PostgreSQL |
| `./garmin db status` | Display inventory |
| `./garmin db verify` | Verify configuration |
| `./garmin db migrations` | Display migration history |
| `./garmin db migrate` | Apply pending migrations |
| `./garmin db backup` | Create a database backup |

## Garmin ingestion

| Command | Purpose |
|---|---|
| `./garmin configure` | Configure Garmin access |
| `./garmin datasets` | Display supported datasets |
| `./garmin import activities` | Import activity summaries |
| `./garmin import history --start 2024-01-01` | Import historical measurements |
| `./garmin sync` | Synchronize recent measurements |
| `./garmin coverage` | Display dataset coverage |

---

# 29. Frequently asked questions

## Does installation download my Garmin activities?

No.

Installation prepares the local application and database.

Use the ingestion commands to retrieve measurements.

## Do I need Garmin credentials to install Garmin Pulse?

No.

Garmin API access is configured separately.

## Do I need to install PostgreSQL manually?

The standard container-based installation runs PostgreSQL inside
a managed container.

## Why does the database use port 55432?

PostgreSQL uses port 5432 internally.

The application exposes the database locally on a different port
to reduce conflicts with existing PostgreSQL installations.

## Why are there zero activities after installation?

No activities have been imported yet.

This is expected for a fresh installation.

## Why does an empty database occupy several megabytes?

PostgreSQL requires storage for internal structures, metadata,
indexes and database objects.

An empty application database still consumes disk space.

## Does stopping PostgreSQL delete my measurements?

Stopping the container does not remove its persistent volume.

## Can I run the installer again?

The installer is designed to reuse a matching environment.

Create a backup before schema upgrades or infrastructure maintenance.

## Can I delete the virtual environment?

The Python environment can normally be recreated by synchronizing
dependencies.

Do not confuse `.venv/` with `.local/`.

## Can I delete the .local directory?

Do not delete it casually.

It contains private configuration and credentials required to manage
the existing installation.

## Are SQL views additional copies of my measurements?

Regular PostgreSQL views do not maintain separate copies of the
underlying records.

They expose saved SQL queries.

## Why are there more responses than activities?

A response and an activity represent different types of information.

A response may contain daily wellness, sleep, stress, heart rate or
another dataset.

Their counts do not need to match.

## Why do I have activities but zero files?

Activity summaries and original activity archives are different
resources.

Importing summaries does not necessarily download original recordings.

## Why are checkpoints different from measurements?

A checkpoint describes an ingestion request and its outcome.

A successful request may return many measurements.

An empty request can also produce a checkpoint.

## Is persistent storage sufficient as a backup?

No.

Persistent storage helps preserve data across ordinary container
lifecycle operations, but it does not prevent every form of data loss.

Maintain independent backups and verify recovery procedures.

---

# 30. Glossary

| Term | Meaning |
|---|---|
| API | Interface used by applications to exchange information |
| Bash | Shell language used to execute terminal scripts |
| CLI | Command-line interface |
| Container | Isolated environment running software |
| Container engine | Software managing containers |
| Database | Organized storage for information |
| Database role | Database identity with defined permissions |
| Dependency | External library required by an application |
| Entry point | Function invoked when an application starts |
| FIT | Binary format used for activity recordings |
| Function | Reusable block of application logic |
| Idempotency | Ability to repeat an operation without unnecessary changes |
| Index | Database structure that can improve query performance |
| Ingestion | Process of retrieving and storing information |
| JSON | Structured information exchange format |
| JSONB | PostgreSQL representation of structured JSON information |
| Lockfile | File recording resolved dependency versions |
| Migration | Version-controlled database structure change |
| Podman | Container management software |
| PostgreSQL | Relational database management system |
| Primary key | Identifier that uniquely identifies a record |
| Python | Programming language used by Garmin Pulse |
| Schema | Logical namespace inside a database |
| SQL | Language used to manage and query relational databases |
| Table | Database object that stores records |
| Transaction | Group of database changes committed or rolled back together |
| uv | Python environment and dependency management tool |
| View | Saved SQL query exposed as a database object |
| Virtual environment | Isolated Python dependency environment |
| Volume | Persistent storage managed by a container runtime |

---

# Final summary

Garmin Pulse separates infrastructure, ingestion and analytics into
distinct responsibilities.

```text
INSTALLATION
    │
    ├── Prepare the application
    ├── Configure PostgreSQL
    ├── Create persistent storage
    ├── Apply database migrations
    └── Verify the installation
            │
            ▼
INGESTION
    │
    ├── Configure Garmin access
    ├── Retrieve measurements
    ├── Preserve original responses
    └── Track ingestion progress
            │
            ▼
ANALYTICS
    │
    ├── Extract structured measurements
    ├── Combine datasets
    ├── Calculate derived measurements
    └── Expose analytical SQL views
```

**Installation creates the foundation of your personal Garmin data
platform.**

**Ingestion fills that foundation with your measurements.**

**Analytics turns those measurements into information that you can
explore and understand.**

---

## Related documentation

- [Project README](../README.md)
- [Installation guide](installation/guide.md)
- [Architecture overview](architecture/overview.md)
- [Database guide](database/guide.md)
- [Installation source](../install.sh)
- [Database runtime](../src/garmin_pulse/runtime.py)
- [Database migrations](../database/migrations/)
