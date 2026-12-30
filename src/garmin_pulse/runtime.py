"""Garmin Pulse database lifecycle and migrations."""

import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from psycopg import sql

from garmin_pulse.core.config import LOCAL, ROOT, STATE, load_state

IMAGE = "docker.io/library/postgres:18"
DATABASE = "garmin_pulse"
CONTAINER = "garmin-pulse-db"
VOLUME = "garmin-pulse-db-data"


def private_write(path: Path, text: str):
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    LOCAL.chmod(0o700)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=LOCAL,
        delete=False,
    ) as file:
        file.write(text)
        name = Path(file.name)

    name.chmod(0o600)
    name.replace(path)


def run(*args, capture=False):
    result = subprocess.run(
        list(args),
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )

    return result.stdout.strip() if capture else None


def inspect(engine, kind, name):
    result = subprocess.run(
        [engine, kind, "inspect", name],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode:
        return None

    data = json.loads(result.stdout)

    return data[0] if isinstance(data, list) else data


def engine_for(state):
    engine = state["engine"]

    if engine not in {"podman", "docker"}:
        raise RuntimeError("Unsupported container runtime.")

    return engine


def owned_container(state):
    engine = engine_for(state)
    data = inspect(engine, "container", CONTAINER)

    if data is None:
        raise RuntimeError("Container missing. Run ./garmin db init.")

    labels = data.get("Config", {}).get("Labels") or {}

    if labels.get("garmin.instance") != state["instance"]:
        raise RuntimeError("Refusing to use unrelated container.")

    mounts = data.get("Mounts", [])

    if not any(
        mount.get("Name") == VOLUME
        and mount.get("Destination") == "/var/lib/postgresql"
        for mount in mounts
    ):
        raise RuntimeError("Unexpected database storage configuration.")

    return data


def connect(state, role="admin", database=DATABASE):
    names = {
        "admin": "garmin_admin",
        "app": "garmin_app",
        "migrator": "garmin_migrator",
        "readonly": "garmin_readonly",
    }

    return psycopg.connect(
        host="127.0.0.1",
        port=state["port"],
        dbname=database,
        user=names[role],
        password=state[f"{role}_password"],
        connect_timeout=3,
    )


def wait_ready(state):
    for _ in range(90):
        try:
            with connect(state) as conn:
                conn.execute("SELECT 1")
                return
        except psycopg.OperationalError:
            time.sleep(1)

    raise RuntimeError("Database readiness timeout.")


def migrations():
    result = []

    for file in sorted((ROOT / "database/migrations").glob("*.sql")):
        match = re.fullmatch(r"(\d{3})_[a-z0-9_]+\.sql", file.name)

        if not match:
            raise RuntimeError(f"Invalid migration: {file.name}")

        version = int(match.group(1))
        text = file.read_text(encoding="utf-8")
        checksum = hashlib.sha256(text.encode()).hexdigest()

        result.append((version, file.name, checksum, text))

    versions = [row[0] for row in result]

    if not result or versions != list(range(1, len(result) + 1)):
        raise RuntimeError("Missing or duplicate migration versions.")

    return result


def migrate(state):
    owned_container(state)
    files = migrations()

    with connect(state) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(71429115)")

        version = int(conn.execute("SHOW server_version_num").fetchone()[0])

        if version // 10000 != 18:
            raise RuntimeError("PostgreSQL 18 required.")

        exists = conn.execute(
            "SELECT to_regclass('meta.schema_migrations')"
        ).fetchone()[0]

        applied = []

        if exists:
            applied = conn.execute(
                """
                SELECT version, filename, checksum
                FROM meta.schema_migrations
                ORDER BY version
                """
            ).fetchall()

        expected = [row[:3] for row in files]

        if applied != expected[: len(applied)]:
            raise RuntimeError("Migration history or checksum mismatch.")

        for number, filename, checksum, text in files:
            if number <= len(applied):
                print("Already applied:", filename)
                continue

            started = time.monotonic()

            print("Applying:", filename)

            conn.execute(text, prepare=False)

            if number == 1:
                conn.execute(
                    """
                    CREATE TABLE meta.schema_migrations (
                        version INTEGER PRIMARY KEY,
                        filename TEXT NOT NULL UNIQUE,
                        checksum TEXT NOT NULL,
                        applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        applied_by TEXT NOT NULL DEFAULT current_user,
                        execution_ms BIGINT NOT NULL
                    )
                    """
                )

                for role in ("app", "migrator", "readonly"):
                    conn.execute(
                        sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                            sql.Identifier("garmin_" + role),
                            sql.Literal(state[f"{role}_password"]),
                        )
                    )

            elapsed = int((time.monotonic() - started) * 1000)

            conn.execute(
                """
                INSERT INTO meta.schema_migrations
                    (version, filename, checksum, execution_ms)
                VALUES (%s, %s, %s, %s)
                """,
                (number, filename, checksum, elapsed),
            )

    print("Migration execution: PASS")


def initialize():
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    LOCAL.chmod(0o700)

    if STATE.exists():
        state = load_state()
    else:
        engine = os.environ.get("GARMIN_CONTAINER_ENGINE")

        if not engine:
            engine = next(
                (e for e in ("podman", "docker") if shutil.which(e)),
                None,
            )

        if engine not in ("podman", "docker"):
            raise RuntimeError("Install Podman or Docker.")

        run(engine, "info", capture=True)

        if inspect(engine, "container", CONTAINER):
            raise RuntimeError("Container name already in use.")

        if inspect(engine, "volume", VOLUME):
            raise RuntimeError("Existing volume detected. Refusing reuse.")

        port = int(os.environ.get("GARMIN_DB_PORT", "55432"))

        if not 1024 <= port <= 65535:
            raise RuntimeError("Invalid database port.")

        state = {
            "engine": engine,
            "instance": secrets.token_hex(16),
            "port": port,
        }

        for role in ("admin", "migrator", "app", "readonly"):
            state[f"{role}_password"] = secrets.token_hex(32)

        private_write(STATE, json.dumps(state, indent=2) + "\n")

    engine = engine_for(state)
    label = "garmin.instance=" + state["instance"]

    run(engine, "info", capture=True)

    volume = inspect(engine, "volume", VOLUME)
    container = inspect(engine, "container", CONTAINER)

    if volume:
        labels = volume.get("Labels") or {}

        if labels.get("garmin.instance") != state["instance"]:
            raise RuntimeError("Unrelated database volume detected.")
    elif container:
        raise RuntimeError("Expected volume missing.")
    else:
        run(engine, "volume", "create", "--label", label, VOLUME)

    if container:
        data = owned_container(state)

        if not data["State"]["Running"]:
            run(engine, "start", CONTAINER)
    else:
        env_file = LOCAL / "postgres.env"

        private_write(
            env_file,
            f"POSTGRES_DB={DATABASE}\n"
            "POSTGRES_USER=garmin_admin\n"
            f"POSTGRES_PASSWORD={state['admin_password']}\n",
        )

        try:
            run(
                engine,
                "run",
                "--detach",
                "--name",
                CONTAINER,
                "--label",
                label,
                "--env-file",
                str(env_file),
                "--publish",
                f"127.0.0.1:{state['port']}:5432",
                "--volume",
                VOLUME + ":/var/lib/postgresql",
                IMAGE,
            )
        finally:
            env_file.unlink(missing_ok=True)

    wait_ready(state)
    migrate(state)
    verify(state)

    print("Database ready on localhost:", state["port"])


def verify(state, database=DATABASE):
    owned_container(state)

    with connect(state, database=database) as conn:
        applied = conn.execute(
            """
            SELECT version, filename, checksum
            FROM meta.schema_migrations
            ORDER BY version
            """
        ).fetchall()

        if applied != [row[:3] for row in migrations()]:
            raise RuntimeError("Database migrations are incomplete.")

        for name in (
            "raw.activity_summaries",
            "raw.garmin_responses",
            "raw.activity_files",
            "raw.ingestion_checkpoints",
            "core.activities",
            "core.daily_wellness",
            "core.daily_sleep",
            "analytics.activities",
            "analytics.daily_health",
            "analytics.monthly_health",
            "analytics.coverage",
            "analytics.inventory",
            "analytics.measurement_coverage",
            "ops.ingestion_status",
        ):
            if not conn.execute("SELECT to_regclass(%s)", (name,)).fetchone()[0]:
                raise RuntimeError(f"Missing object: {name}")

    for role in ("migrator", "app", "readonly"):
        with connect(state, role, database) as conn:
            conn.execute("SELECT 1")
            print("Login PASS:", role)

    with connect(state, "readonly", database) as conn:
        conn.execute("SELECT * FROM analytics.daily_health LIMIT 1")

        if conn.execute(
            "SELECT has_schema_privilege(current_user,'raw','USAGE')"
        ).fetchone()[0]:
            raise RuntimeError("Unexpected reporting raw access.")

    print("Database verification: PASS")


def status(state):
    data = owned_container(state)

    print("Container:", CONTAINER)
    print("Engine:", state["engine"])
    print("Running:", data["State"]["Running"])
    print("Host: 127.0.0.1")
    print("Port:", state["port"])
    print("Database:", DATABASE)
    print("Volume:", VOLUME)

    if not data["State"]["Running"]:
        return

    with connect(state) as conn:
        version = conn.execute("SHOW server_version").fetchone()[0]
        print("PostgreSQL:", version)

        rows = conn.execute(
            """
            SELECT version, filename
            FROM meta.schema_migrations
            ORDER BY version
            """
        ).fetchall()

        for version, filename in rows:
            print(f"Migration {version:03d}: {filename}")

        inventory = conn.execute("SELECT * FROM analytics.inventory").fetchone()

        for name, value in zip(
            ("Activities", "Responses", "Files", "Checkpoints", "Size"),
            inventory,
            strict=True,
        ):
            print(f"{name}: {value}")


def backup(state):
    owned_container(state)
    engine = engine_for(state)

    destination = ROOT / "backups"
    destination.mkdir(mode=0o700, exist_ok=True)

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    path = destination / f"garmin-{stamp}.dump"
    remote = f"/tmp/garmin-{stamp}.dump"

    try:
        run(
            engine,
            "exec",
            CONTAINER,
            "pg_dump",
            "-U",
            "garmin_admin",
            "-d",
            DATABASE,
            "-Fc",
            "-f",
            remote,
        )

        run(
            engine,
            "exec",
            CONTAINER,
            "pg_restore",
            "--list",
            remote,
            capture=True,
        )

        remote_hash = run(
            engine,
            "exec",
            CONTAINER,
            "sha256sum",
            remote,
            capture=True,
        ).split()[0]

        run(engine, "cp", f"{CONTAINER}:{remote}", str(path))
        path.chmod(0o600)

        with path.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()

        if digest != remote_hash:
            raise RuntimeError("Backup transfer checksum mismatch.")

        path.with_suffix(".dump.sha256").write_text(
            digest + "\n",
            encoding="utf-8",
        )

        print("Backup created:", path)
        print("Archive inventory verified.")
        print("Transfer checksum verified.")
        print("Run db restore for a full recovery test.")

    finally:
        run(engine, "exec", CONTAINER, "rm", "-f", remote)


def restore(state, filename):
    owned_container(state)

    path = Path(filename).expanduser().resolve()
    checksum_path = path.with_suffix(".dump.sha256")

    if not path.is_file() or not checksum_path.is_file():
        raise RuntimeError("Backup or checksum file missing.")

    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()

    if digest != checksum_path.read_text().strip():
        raise RuntimeError("Backup checksum mismatch.")

    engine = engine_for(state)
    target = "garmin_restore_" + secrets.token_hex(5)
    remote = f"/tmp/{target}.dump"

    print("Restoring into separate database:", target)

    try:
        run(engine, "cp", str(path), f"{CONTAINER}:{remote}")

        run(
            engine,
            "exec",
            CONTAINER,
            "createdb",
            "-U",
            "garmin_admin",
            target,
        )

        run(
            engine,
            "exec",
            CONTAINER,
            "pg_restore",
            "-U",
            "garmin_admin",
            "-d",
            target,
            "--exit-on-error",
            "--single-transaction",
            remote,
        )

        verify(state, target)

        print("Recovery database:", target)
        print("Original database unchanged.")

    finally:
        run(engine, "exec", CONTAINER, "rm", "-f", remote)


def database_command(action, filename=None):
    if action == "init":
        initialize()
        return

    state = load_state()
    engine = engine_for(state)

    if action == "status":
        status(state)

    elif action == "verify":
        verify(state)

    elif action == "migrate":
        migrate(state)

    elif action == "migrations":
        owned_container(state)

        with connect(state) as conn:
            rows = conn.execute(
                """
                SELECT version, filename, applied_at, execution_ms
                FROM meta.schema_migrations
                ORDER BY version
                """
            ).fetchall()

            for row in rows:
                print(*row)

    elif action == "start":
        owned_container(state)
        run(engine, "start", CONTAINER)
        wait_ready(state)

    elif action == "stop":
        owned_container(state)
        run(engine, "stop", CONTAINER)

    elif action == "backup":
        backup(state)

    elif action == "restore":
        restore(state, filename)
