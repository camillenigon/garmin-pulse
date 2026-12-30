# Everyday usage

This guide explains how to use Garmin Pulse after installation.

## Start Garmin Pulse after restarting your Mac

Open Terminal.

Navigate to the directory where you installed Garmin Pulse.

For example:

```bash
cd "$HOME/garmin-pulse"
```

Check your Podman machine:

```bash
podman machine list
```

If the default machine is stopped:

```bash
podman machine start
```

Start the database if it is not already running:

```bash
./garmin db start
```

Check its status:

```bash
./garmin db status
```

You do not need to reinstall the application after restarting
your computer.

## Synchronize recent data

```bash
./garmin sync
```

To synchronize a specific recent period:

```bash
./garmin sync --days 30
```

## Import activities

```bash
./garmin import activities
```

## Check data coverage

```bash
./garmin coverage
```

## List available datasets

```bash
./garmin datasets
```

## Verify database health

```bash
./garmin db verify
```

## Check database migrations

```bash
./garmin db migrations
```

## Create a backup

```bash
./garmin db backup
```

Create backups regularly and before upgrading Garmin Pulse.

Backups contain private personal measurements.

## Stop Garmin Pulse

```bash
./garmin db stop
```

Stopping the database does not remove its persistent volume.

You can start it again later:

```bash
./garmin db start
```

Do not delete the database volume or Podman machine.

## Command reference

| Task | Command |
|---|---|
| Application version | `./garmin --version` |
| System diagnostics | `./garmin doctor` |
| Configure Garmin | `./garmin configure` |
| Start database | `./garmin db start` |
| Stop database | `./garmin db stop` |
| Database status | `./garmin db status` |
| Verify database | `./garmin db verify` |
| List migrations | `./garmin db migrations` |
| Import activities | `./garmin import activities` |
| Synchronize recent data | `./garmin sync` |
| Synchronize 30 days | `./garmin sync --days 30` |
| List datasets | `./garmin datasets` |
| Check data coverage | `./garmin coverage` |
| Create backup | `./garmin db backup` |

## Where is my data stored?

| Location | Purpose |
|---|---|
| `.local/database.json` | Private database configuration |
| `.local/garmin.key` | Private Garmin API credentials |
| `.venv/` | Python environment |
| `backups/` | Database recovery archives |
| `garmin-pulse-db-data` | Default persistent PostgreSQL volume |

The database volume is managed by the container runtime.

The `.env.example` file is a configuration reference.
It is not the runtime credential store.

Preserve your private configuration and database backups.

Never publish these files.

## Additional documentation

- [Installation](../installation/guide.md)
- [First run](../installation/first-run.md)
- [Troubleshooting](../installation/troubleshooting.md)
- [Database guide](../database/guide.md)
- [Data ingestion](../ingestion/guide.md)
- [Backup and recovery](../database/recovery.md)
