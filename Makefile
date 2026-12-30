.PHONY: help setup doctor test lint format check

help:
	@echo "Garmin Pulse"
	@echo ""
	@echo "make setup    Install development dependencies"
	@echo "make doctor   Check system prerequisites"
	@echo "make test     Run automated tests"
	@echo "make lint     Run source code checks"
	@echo "make format   Format source code"
	@echo "make check    Run all source and unit checks"

setup:
	uv sync --locked

doctor:
	./garmin doctor

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check .

format:
	uv run --locked ruff format .

check:
	uv run --locked ruff check .
	uv run --locked ruff format --check .
	uv run --locked pytest

.PHONY: test-db

test-db:
	./tests/integration/test_database.sh

.PHONY: install db-init db-start db-stop db-status db-verify db-backup

install:
	./install.sh

db-init:
	./garmin db init

db-start:
	./garmin db start

db-stop:
	./garmin db stop

db-status:
	./garmin db status

db-verify:
	./garmin db verify

db-backup:
	./garmin db backup
