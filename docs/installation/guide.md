# Installation guide

## 1. Prerequisites

Install Git, uv and a container runtime.

The primary development environment is macOS with Podman.

Verify the prerequisites:

```bash
git --version
uv --version
podman --version
podman machine list
podman info
```

Ensure the Podman machine is running.

## 2. Installation

From the repository root:

```bash
./install.sh
```

The installer performs these operations:

1. Install locked Python dependencies.
2. Check prerequisite executables.
3. Generate private database credentials.
4. Create a dedicated PostgreSQL volume.
5. Create a PostgreSQL container.
6. Apply outstanding SQL migrations.
7. Verify database authentication and access.

No Garmin API key is required for installation.

## 3. Default database configuration

| Setting | Default |
|---|---|
| Database engine | PostgreSQL 18 |
| Host | 127.0.0.1 |
| Port | 55432 |
| Database | garmin_pulse |
| Container | garmin-pulse-db |
| Volume | garmin-pulse-db-data |
| Reporting user | garmin_readonly |

Choose a different port before initial installation:

```bash
GARMIN_DB_PORT=55433 ./install.sh
```

Choose Docker before initial installation:

```bash
GARMIN_CONTAINER_ENGINE=docker ./install.sh
```

The runtime retains the selected engine and port in local configuration.

## 4. Verify installation

```bash
./garmin --version
./garmin doctor
./garmin db verify
./garmin db status
./garmin db migrations
```

## 5. Configure Garmin

```bash
./garmin configure
```

Enter your personal API key when prompted.

The key is not displayed while typing.

## 6. Import measurements

```bash
./garmin import activities
./garmin import history --start 2024-01-01
```

## 7. Local storage

| Path | Content |
|---|---|
| .local/database.json | Database configuration and passwords |
| .local/garmin.key | Garmin API key |
| .venv/ | Python environment |
| backups/ | PostgreSQL recovery archives |

The runtime does not read credentials from `.env.example`.
That file is a configuration reference only.

## 8. Start and stop

```bash
./garmin db stop
./garmin db start
```

Stopping the container does not delete the persistent database.

## 9. Upgrade

Create a backup and review release notes before upgrades.

After checking out a compatible update:

```bash
uv sync --locked
./garmin db migrate
./garmin db verify
```
