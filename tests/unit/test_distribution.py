"""Garmin Pulse database distribution tests."""

from pathlib import Path

from garmin_pulse.cli import DATASETS, main
from garmin_pulse.runtime import migrations

ROOT = Path(__file__).resolve().parents[2]


def test_migrations_are_ordered():
    files = migrations()

    assert len(files) >= 4

    assert [row[0] for row in files] == list(range(1, len(files) + 1))


def test_migrations_have_checksums():
    for _, _, checksum, _ in migrations():
        assert len(checksum) == 64


def test_dataset_catalog():
    assert "daily_summaries" in DATASETS
    assert "sleep_summaries" in DATASETS
    assert "hrv" in DATASETS
    assert "activity_files" in DATASETS


def test_dataset_command(capsys):
    assert main(["datasets"]) == 0
    assert "daily_summaries" in capsys.readouterr().out


def test_documentation_exists():
    for name in (
        "README.md",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "docs/architecture/overview.md",
        "docs/installation/guide.md",
        "docs/database/guide.md",
        "docs/database/recovery.md",
        "docs/database/data-dictionary.md",
        "docs/ingestion/guide.md",
    ):
        assert (ROOT / name).is_file()


def test_legacy_personal_date_removed():
    text = (ROOT / "scripts/ingest_all.py").read_text()

    assert "date(2026, 8, 11)" not in text


def test_privacy_rules():
    text = (ROOT / ".gitignore").read_text()

    assert ".local/" in text
    assert "/backups/" in text
    assert "*.dump" in text


def test_installer_exists():
    assert (ROOT / "install.sh").is_file()


def test_daily_analytics_migration():
    text = (ROOT / "database/migrations/004_daily_analytics.sql").read_text()

    assert "analytics.daily_health" in text
    assert "analytics.monthly_health" in text
    assert "analytics.measurement_coverage" in text
