# Your first Garmin Pulse session

This guide takes you from a completed installation to your first
imported Garmin measurements.

Complete the [Installation guide](guide.md) before continuing.

Garmin Pulse currently provides a command-line interface and
PostgreSQL analytics.

A graphical dashboard is not included in this release.

## 1. Open the application directory

Open Terminal and navigate to the directory where you cloned
Garmin Pulse.

For example, if you cloned it into your home directory:

```bash
cd "$HOME/garmin-pulse"
```

All commands below must be executed from the repository root.

## 2. Check the application

```bash
./garmin --version
```

The application should print its installed version.

Check the local prerequisites:

```bash
./garmin doctor
```

The doctor command checks prerequisite executables.

It does not independently verify database connectivity or
Garmin API connectivity.

## 3. Check your database

```bash
./garmin db status
./garmin db verify
./garmin db migrations
```

Confirm that:

- PostgreSQL is running.
- Database verification succeeds.
- The required migrations have been applied.

If verification fails, see
[Troubleshooting](troubleshooting.md).

## 4. Configure Garmin access

Online imports require your own Garmin Personal API key.

If you do not have an API key, you can still install Garmin Pulse
and explore its database structure.

To configure your key:

```bash
./garmin configure
```

Enter the key when prompted.

The key is not displayed while typing.

Never paste your API key into a GitHub issue, commit, screenshot
or public support request.

Use only one Garmin account per database.

## 5. Import your activities

```bash
./garmin import activities
```

Allow the import to complete.

The amount of available history depends on your account and
the data available through the API.

## 6. Import recent wellness data

Start with a recent date range:

```bash
./garmin sync --days 30
```

This provides an initial dataset before importing a longer history.

## 7. Check your imported data

List the available datasets:

```bash
./garmin datasets
```

Inspect data coverage:

```bash
./garmin coverage
```

Review the available measurements and imported date ranges.

Some datasets may not be available for every Garmin account
or device.

## 8. Import historical measurements

Choose a starting date appropriate for your Garmin history.

For example:

```bash
./garmin import history --start 2024-01-01
```

By default, historical ingestion imports daily and sleep summaries.

Additional datasets can be requested separately.

### Heart rate variability

```bash
./garmin import history --start 2024-01-01 --dataset hrv
```

### Heart rate

```bash
./garmin import history --start 2024-01-01 --dataset heart_rate
```

### Stress

```bash
./garmin import history --start 2024-01-01 --dataset stress
```

Large historical imports may take time.

See the [Data ingestion guide](../ingestion/guide.md)
for more information.

## 9. Explore your measurements

Garmin Pulse stores measurements in PostgreSQL.

Using a PostgreSQL-compatible SQL client, you can query the
analytical views.

Example:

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

Useful resources:

- [Database guide](../database/guide.md)
- [Data dictionary](../database/data-dictionary.md)
- [Example SQL queries](../../examples/sql/queries.sql)

The results depend on the data imported into your database.

## 10. Create your first backup

After successfully importing your measurements:

```bash
./garmin db backup
```

Backups contain private health measurements.

Keep them in a secure location and maintain a separate protected
copy where appropriate.

See [Backup and recovery](../database/recovery.md).

## What's next?

You are ready to use Garmin Pulse.

Continue with:

- [Everyday usage](../usage/daily-usage.md)
- [Data ingestion](../ingestion/guide.md)
- [Troubleshooting](troubleshooting.md)
