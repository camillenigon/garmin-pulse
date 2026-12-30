# Garmin Pulse architecture

Garmin Pulse is a modular, local-first data platform.

## Components

1. Database
2. Garmin data connector
3. Analytics
4. Dashboard
5. Intelligence

## Engineering principles

- Reproducible installation
- Version-controlled database changes
- Repeatable ingestion
- Preservation of original Garmin payloads
- Explicit measurement units
- Missing data is not replaced with zero
- Local storage of personal measurements
- Independent component testing

## Initial implementation target

- macOS
- PostgreSQL 18
- Podman
- Python 3.14
- uv

The database must remain independently usable without
the dashboard or artificial intelligence components.
