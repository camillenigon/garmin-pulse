# Development environment

## Requirements

- Python 3.14
- uv
- Git
- Podman or Docker for database development

## Install dependencies

    uv sync --locked

## Check prerequisites

    ./garmin doctor

## Run unit tests

    uv run --locked pytest

## Run source checks

    uv run --locked ruff check .

## Status

The foundation release includes local PostgreSQL provisioning,
database migrations, Garmin data ingestion and analytical SQL views.

The dashboard and AI assistant are not included in this release.

## Additional resources

- [Installation guide](guide.md)
- [Architecture](../architecture/overview.md)
- [Database guide](../database/guide.md)
- [Data ingestion](../ingestion/guide.md)
- [Contribution guidelines](../../CONTRIBUTING.md)

## Development safety

Use an isolated database environment for integration testing.

Do not publish credentials, personal Garmin exports or database
backups.

Do not modify previously applied SQL migrations.
Create a new migration instead.
