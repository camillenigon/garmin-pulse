# Security and privacy

Never publish:

- Garmin API keys.
- Authentication tokens.
- Database passwords.
- Database dumps.
- Personal Garmin measurements.
- GPS coordinates.
- Private configuration files.

Keep `.local/` and `backups/` private.

The database is intended for local deployment.

Do not expose PostgreSQL directly to the public internet.

Only execute trusted SQL migrations and restore trusted database archives.

Report sensitive issues privately to the repository maintainer.
