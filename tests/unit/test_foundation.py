"""Tests for the Garmin Pulse project foundation."""

import tomllib
from pathlib import Path

from garmin_pulse import __version__
from garmin_pulse.cli import main

ROOT = Path(__file__).resolve().parents[2]


def test_project_version():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert __version__ == metadata["project"]["version"]


def test_cli_help(capsys):
    assert main([]) == 0

    output = capsys.readouterr().out

    assert "Garmin Pulse" in output
    assert "doctor" in output


def test_environment_template_has_no_credentials():
    template = (ROOT / ".env.example").read_text(encoding="utf-8")

    for line in template.splitlines():
        if "=" not in line or line.startswith("#"):
            continue

        key, value = line.split("=", 1)

        if key.endswith(("_PASSWORD", "_API_KEY")):
            assert value.strip() == ""


def test_required_files():
    for filename in (
        "README.md",
        ".gitignore",
        ".env.example",
        "pyproject.toml",
        ".python-version",
        "garmin",
    ):
        assert (ROOT / filename).is_file()
