from __future__ import annotations

import datetime as dt
import decimal
import json
import math
import os
import random
import re
import secrets
import subprocess
import sys
import threading
import webbrowser

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT / "src"))

HOST = "127.0.0.1"
PORT = int(os.environ.get("GARMIN_DASHBOARD_PORT", "8080"))

TOKEN = secrets.token_urlsafe(32)

VIEWS = {
    "health": "analytics.daily_health",
    "activities": "analytics.activities",
    "monthly": "analytics.monthly_health",
    "inventory": "analytics.inventory",
    "coverage": "analytics.coverage",
    "measurements": "analytics.measurement_coverage",
    "ingestion": "ops.ingestion_status",
}

DATE_NAMES = [
    "calendar_date", "activity_date", "measurement_date",
    "health_date", "summary_date", "day", "date",
    "start_time_local", "start_time_gmt", "start_time",
    "activity_start_time", "started_at", "start_date",
    "month", "month_start", "recorded_at",
]

SENSITIVE = re.compile(
    r"password|secret|token|credential|api_key|email|latitude|longitude|"
    r"(^|_)lat($|_)|(^|_)lon($|_)|(^|_)lng($|_)|gps|polyline|"
    r"payload|response_body|raw_json|file_path|archive|"
    r"error_message|last_error|profile_id|account_id|user_id",
    re.I,
)

LOCK = threading.Lock()

STATE_DIR = (
    Path.home()
    / "Library"
    / "Application Support"
    / "GarminPulse"
    / "dashboard"
)

STATE_DIR.mkdir(parents=True, exist_ok=True)
STORAGE = STATE_DIR / "sync-history.json"

job = {
    "running": False,
    "stage": "Ready",
    "result": None,
    "started": None,
    "finished": None,
}

def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def history():
    try:
        return json.loads(STORAGE.read_text())[:50]
    except (OSError, ValueError, TypeError):
        return []

def save_history(item):
    data = [item] + history()
    tmp = STORAGE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data[:50], indent=2))
    tmp.chmod(0o600)
    tmp.replace(STORAGE)

def normalize(value):
    if value is None:
        return None
    if isinstance(value, (dt.date, dt.time, dt.datetime)):
        return value.isoformat()
    if isinstance(value, dt.timedelta):
        return value.total_seconds()
    if isinstance(value, decimal.Decimal):
        value = float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)[:300]

def connection():
    from garmin_pulse.db.connection import get_connection
    return get_connection()

def find_date(columns):
    names = {c.lower(): c for c in columns}
    for key in DATE_NAMES:
        if key in names:
            return names[key]
    return None

def read_view(key, days):
    from psycopg import sql
    from psycopg.rows import dict_row

    schema, name = VIEWS[key].split(".")
    table = sql.Identifier(schema, name)

    with connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '15s'")

            cur.execute(
                sql.SQL("SELECT * FROM {} LIMIT 0").format(table)
            )

            columns = [
                d.name for d in cur.description
                if not SENSITIVE.search(d.name)
                and d.type_code not in (17, 114, 3802)
            ]

            if not columns:
                return {
                    "columns": [],
                    "rows": [],
                    "date": None,
                    "truncated": False,
                }

            date_col = find_date(columns)

            query = sql.SQL("SELECT {} FROM {}").format(
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                table,
            )

            args = []

            if date_col and key in ("health", "activities", "monthly"):
                if days:
                    cutoff = dt.date.today() - dt.timedelta(days=days - 1)
                    query += sql.SQL(" WHERE {}::date >= %s").format(
                        sql.Identifier(date_col)
                    )
                    args.append(cutoff)

                query += sql.SQL(
                    " ORDER BY {} DESC NULLS LAST"
                ).format(sql.Identifier(date_col))

            query += sql.SQL(" LIMIT 10001")

            cur.execute(query, args)
            results = cur.fetchall()

            return {
                "columns": columns,
                "date": date_col,
                "truncated": len(results) > 10000,
                "rows": [
                    {k: normalize(v) for k, v in row.items()}
                    for row in results[:10000]
                ],
            }

def safe_error(exc):
    code = getattr(exc, "sqlstate", None)
    messages = {
        "42P01": "Database view not found.",
        "42501": "Database user lacks permission to read this view.",
        "57014": "Database query exceeded the time limit.",
        "42846": "The detected date column needs an explicit mapping.",
        "22007": "A date column needs an explicit mapping.",
    }

    if code in messages:
        return messages[code]

    if isinstance(exc, TypeError):
        return (
            "The existing get_connection() function requires "
            "a different calling convention."
        )

    return (
        f"{type(exc).__name__}: unable to read the existing database. "
        "Check the local database and Garmin Pulse configuration."
    )

def personal_data(days):
    result = {
        "mode": "personal",
        "views": {},
        "errors": {},
        "generated": now(),
    }

    for key in VIEWS:
        try:
            result["views"][key] = read_view(key, days)
        except Exception as exc:
            result["errors"][key] = safe_error(exc)
            if key == "health" and not getattr(exc, "sqlstate", None):
                break

    result["connected"] = bool(result["views"])

    return result

def demo_data(days):
    rng = random.Random(90210)
    today = dt.date.today()
    health = []
    activities = []

    for offset in range(364, -1, -1):
        day = today - dt.timedelta(days=offset)
        date = day.isoformat()

        is_run = day.weekday() in (1, 3, 5)
        is_walk = day.weekday() in (0, 2, 6)

        distance = (
            round(rng.uniform(5, 16), 2)
            if is_run else
            round(rng.uniform(2, 6), 2)
            if is_walk else 0
        )

        sleep = round(
            max(4.5, min(9.5, rng.gauss(7.45, 0.75))), 2
        )

        stress = rng.randint(18, 53)

        health.append({
            "calendar_date": date,
            "steps": int(rng.randint(3500, 8700) + distance * 850),
            "resting_heart_rate": rng.randint(48, 59),
            "average_heart_rate": rng.randint(63, 81),
            "sleep_hours": sleep,
            "sleep_score": min(99, int(sleep * 10 + rng.randint(0, 12))),
            "hrv": round(rng.uniform(42, 72), 1),
            "average_stress": stress,
            "body_battery": rng.randint(48, 100),
            "calories": int(rng.randint(1850, 2350) + distance * 62),
        })

        if distance:
            pace = (
                rng.uniform(4.7, 6.3)
                if is_run else rng.uniform(9, 12)
            )

            activities.append({
                "activity_date": date,
                "activity_name": (
                    "Morning Run" if is_run else "Afternoon Walk"
                ),
                "activity_type": "Running" if is_run else "Walking",
                "distance_km": distance,
                "duration_seconds": round(distance * pace * 60),
                "average_heart_rate": (
                    rng.randint(133, 159)
                    if is_run else rng.randint(87, 114)
                ),
                "max_heart_rate": (
                    rng.randint(161, 184)
                    if is_run else rng.randint(118, 135)
                ),
                "calories": int(distance * (65 if is_run else 42)),
            })

    if days:
        cutoff = (today - dt.timedelta(days=days - 1)).isoformat()

        health = [
            row for row in health
            if row["calendar_date"] >= cutoff
        ]

        activities = [
            row for row in activities
            if row["activity_date"] >= cutoff
        ]

    def view(rows, date=None):
        return {
            "columns": list(rows[0]) if rows else [],
            "rows": rows,
            "date": date,
            "truncated": False,
        }

    months = {}

    for record in health:
        month = record["calendar_date"][:7]
        months.setdefault(month, []).append(record)

    monthly = []

    for month, records in months.items():
        monthly.append({
            "month": month,
            "days": len(records),
            "total_steps": sum(r["steps"] for r in records),
            "average_sleep_hours": round(
                sum(r["sleep_hours"] for r in records) / len(records), 2
            ),
            "average_resting_hr": round(
                sum(r["resting_heart_rate"] for r in records)
                / len(records), 1
            ),
        })

    inventory = [
        {"dataset": "Daily health", "records": len(health)},
        {"dataset": "Activities", "records": len(activities)},
        {"dataset": "Monthly health", "records": len(monthly)},
    ]

    coverage = [
        {
            "dataset": "Daily health",
            "first_date": health[0]["calendar_date"],
            "last_date": health[-1]["calendar_date"],
            "days_with_data": len(health),
        }
    ]

    measurements = [
        {
            "measurement": key,
            "available_days": len(health),
            "coverage_percent": 100,
        }
        for key in health[0]
        if key != "calendar_date"
    ]

    return {
        "mode": "demo",
        "connected": False,
        "generated": now(),
        "errors": {},
        "views": {
            "health": view(health[::-1], "calendar_date"),
            "activities": view(activities[::-1], "activity_date"),
            "monthly": view(monthly[::-1], "month"),
            "inventory": view(inventory),
            "coverage": view(coverage),
            "measurements": view(measurements),
            "ingestion": view([
                {
                    "source": "Synthetic generator",
                    "status": "Available",
                    "days_generated": 365,
                }
            ]),
        },
    }

def run_cli(args):
    code = (
        "import sys;"
        "from garmin_pulse.cli import main;"
        "sys.exit(main())"
    )

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get(
        "PYTHONPATH", ""
    )

    return subprocess.run(
        [sys.executable, "-c", code, *args],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=3600,
        check=False,
    ).returncode

def synchronize(include_activities):
    started = now()
    result = "completed"
    message = "Synchronization command completed successfully."

    try:
        with LOCK:
            job["stage"] = "Refreshing recent Garmin wellness data"

        wellness = run_cli(["sync"])

        if wellness != 0:
            result = "failed"
            message = (
                f"garmin sync exited with code {wellness}. "
                "Run uv run garmin sync in Terminal to inspect "
                "the existing CLI error or authentication requirements."
            )

        elif include_activities:
            with LOCK:
                job["stage"] = "Importing activity summaries"

            activities = run_cli(["import", "activities"])

            if activities != 0:
                result = "partial"
                message = (
                    "Wellness synchronization completed. "
                    f"Activity import exited with code {activities}."
                )
            else:
                message = "Wellness and activity commands completed."

    except subprocess.TimeoutExpired:
        result = "failed"
        message = "Synchronization exceeded the one-hour time limit."

    except Exception as exc:
        result = "failed"
        message = f"Synchronization stopped: {type(exc).__name__}."

    finished = now()

    record = {
        "started": started,
        "finished": finished,
        "status": result,
        "message": message,
    }

    with LOCK:
        try:
            save_history(record)
        except OSError:
            message += " Could not save local synchronization history."

        job.update({
            "running": False,
            "stage": "Ready",
            "result": result,
            "message": message,
            "finished": finished,
        })

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, data, mime="application/json"):
        if mime == "application/json":
            data = json.dumps(data, allow_nan=False).encode()

        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'none'; "
            "form-action 'none'",
        )
        self.end_headers()

        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def authorized(self):
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return False

        return secrets.compare_digest(
            self.headers.get("X-Dashboard-Token", ""),
            TOKEN,
        )

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path

        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.send(403, {"error": "Invalid host."})

        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
        }

        if path in files:
            filename, mime = files[path]
            return self.send(200, (WEB / filename).read_bytes(), mime)

        if not self.authorized():
            return self.send(403, {"error": "Open the dashboard from Terminal."})

        if path == "/api/data":
            params = parse_qs(parsed.query)
            mode = params.get("mode", ["demo"])[0]

            try:
                days = int(params.get("days", ["30"])[0])
            except ValueError:
                return self.send(400, {"error": "Invalid range."})

            if days not in (0, 1, 7, 30, 90, 180, 365):
                return self.send(400, {"error": "Invalid range."})

            if mode == "demo":
                return self.send(200, demo_data(days))

            if mode == "personal":
                return self.send(200, personal_data(days))

            return self.send(400, {"error": "Invalid mode."})

        if path == "/api/status":
            with LOCK:
                return self.send(200, {
                    "job": dict(job),
                    "history": history(),
                })

        return self.send(404, {"error": "Not found."})

    def do_POST(self):
        if not self.authorized():
            return self.send(403, {"error": "Forbidden."})

        if self.headers.get("Origin") != f"http://{HOST}:{PORT}":
            return self.send(403, {"error": "Invalid origin."})

        if self.path != "/api/personal/sync":
            return self.send(404, {"error": "Not found."})

        if self.headers.get("Content-Type") != "application/json":
            return self.send(400, {"error": "JSON required."})

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 1024:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except (ValueError, TypeError):
            return self.send(400, {"error": "Invalid request."})

        if payload.get("mode") != "personal":
            return self.send(400, {"error": "Personal mode required."})

        with LOCK:
            if job["running"]:
                return self.send(409, dict(job))

            job.update({
                "running": True,
                "stage": "Preparing synchronization",
                "result": None,
                "message": "",
                "started": now(),
                "finished": None,
            })

            threading.Thread(
                target=synchronize,
                args=(payload.get("activities") is True,),
                daemon=False,
            ).start()

            return self.send(202, dict(job))

if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)

    url = f"http://{HOST}:{PORT}/#{TOKEN}"

    print()
    print("==============================================")
    print(" GARMIN PULSE - PERSONAL HEALTH DASHBOARD")
    print("==============================================")
    print()
    print(" Dashboard running on 127.0.0.1:", PORT)
    print(" Browser launch URL (keep private):")
    print()
    print(" ", url)
    print()
    print(" Press Ctrl+C to stop.")
    print()

    threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard...")
    finally:
        server.server_close()
