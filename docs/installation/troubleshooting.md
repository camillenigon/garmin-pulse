# Troubleshooting

## Check prerequisites

```bash
./garmin doctor
```

## Podman unavailable

```bash
podman machine list
podman info
```

Ensure the correct Podman machine is running.

## Database unavailable

```bash
podman ps -a
./garmin db status
```

Check that the configured localhost port is available.

## Container or volume ownership conflict

The installer will not automatically adopt unrelated containers
or database volumes.

Do not delete existing volumes to resolve ownership conflicts.

Recover the correct private database configuration and investigate first.

## Migration checksum mismatch

Do not edit an already applied migration.

Restore the original migration file and implement the modification
as a new migration.

## Garmin authentication error

Verify that the configured API key belongs to your own account.

```bash
./garmin configure
```

Do not publish your API key in bug reports.

## Missing measurements

```bash
./garmin coverage
```

Refresh the affected date range or dataset.

Availability may depend on account permissions, API support and
device capabilities.

## Database verification

```bash
./garmin db verify
```

## Development checks

```bash
make check
make test-db
```
