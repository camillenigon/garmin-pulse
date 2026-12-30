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

Database installation and Garmin ingestion are not yet
implemented in this rebuild.
