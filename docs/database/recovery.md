# Backup and recovery

## Create a database backup

```bash
./garmin db backup
```

Backups are stored under `backups/`.

Each successful backup contains:

- PostgreSQL custom-format archive.
- SHA-256 checksum file.

Archive readability and transfer integrity are checked during creation.

## Restore a trusted backup

```bash
./garmin db restore backups/garmin-YYYYMMDD-HHMMSS-XXXXXX.dump
```

Replace the example filename with the actual generated filename.

The restore operation:

1. Checks the archive checksum.
2. Creates a separately named recovery database.
3. Restores the PostgreSQL archive.
4. Checks database objects and migration metadata.
5. Verifies application and reporting logins.

The active database is not overwritten.

A failed restore may leave its separately named database for inspection.

## Recovery limitations

The restoration command is intended for trusted backups created with
this implementation and compatible database migrations.

Database dumps do not independently contain all cluster-level roles.

Preserve the private installation configuration separately.

The initialization process can recreate the standard database roles.

Successful structural verification does not compare every individual
measurement in the original and restored databases.

## Recommended backup policy

- Back up before database upgrades.
- Keep backups outside version control.
- Keep an encrypted external recovery copy.
- Test restoration periodically.
- Never restore an untrusted PostgreSQL archive.
- Treat all recovery files as private health information.
