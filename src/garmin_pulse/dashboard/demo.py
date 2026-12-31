"""Synthetic demonstration data. No PostgreSQL or Garmin access."""

from __future__ import annotations

from datetime import date, timedelta
import math
import random

import pandas as pd


def generate_demo(today: date) -> dict[str, pd.DataFrame]:
    rng = random.Random(20261231)

    health = []
    activities = []

    for i in range(365):
        day = today - timedelta(days=364-i)

        running = day.weekday() in (1, 3, 5)
        walking = day.weekday() in (0, 2)
        cycling = day.weekday() == 6

        seasonal = math.sin(i / 45)

        sleep = round(
            min(9.5, max(4.2, rng.gauss(7.4, 0.75))),
            2,
        )

        stress = max(
            10,
            min(85, int(rng.gauss(32, 8) + (7-sleep)*4)),
        )

        resting = round(
            rng.gauss(54, 2.2) + (7-sleep)*1.5 + seasonal,
            1,
        )

        battery_max = min(
            100,
            max(30, int(sleep*10 + rng.uniform(-5, 16))),
        )

        battery_min = max(
            5,
            battery_max - rng.randint(32, 73),
        )

        distance = 0.0
        duration = 0.0
        sport = None
        hr = None

        if running:
            sport = "running"

            distance = round(
                rng.uniform(8, 18)
                if day.weekday() == 5
                else rng.uniform(4, 10),
                2,
            )

            duration = round(
                distance*rng.uniform(4.7, 6.1),
                2,
            )

            hr = rng.randint(132, 157)

        elif walking:
            sport = "walking"
            distance = round(rng.uniform(2, 7), 2)
            duration = round(distance*rng.uniform(9, 12), 2)
            hr = rng.randint(85, 111)

        elif cycling:
            sport = "cycling"
            distance = round(rng.uniform(20, 65), 2)
            duration = round(distance*rng.uniform(2, 3.2), 2)
            hr = rng.randint(115, 145)

        activity_calories = int(
            duration * (
                11 if running else
                7 if cycling else
                4
            )
        )

        if sport:
            activities.append({
                "activity_id": 100000+i,
                "started_at": (
                    pd.Timestamp(day)
                    + pd.Timedelta(hours=rng.randint(6, 18))
                ),
                "sport": sport,
                "distance_km": distance,
                "duration_min": duration,
                "average_hr": hr,
                "max_hr": hr+rng.randint(10, 26),
                "calories": activity_calories,
                "training_load": round(
                    duration*(1.7 if running else .8),
                    1,
                ),
            })

        steps = rng.randint(3500, 8000)

        if running or walking:
            steps += int(distance*1050)

        health.append({
            "calendar_date": pd.Timestamp(day),
            "steps": steps,
            "resting_hr": resting,
            "stress": stress,
            "battery_max": battery_max,
            "battery_min": battery_min,
            "battery_range": battery_max-battery_min,
            "calories": rng.randint(1850, 2250)+activity_calories,
            "sleep_hours": sleep,
            "sleep_score": min(
                100,
                int(sleep*9.5+rng.uniform(1, 15)),
            ),
            "sleep_hr": round(resting+rng.uniform(-4, 4), 1),
            "hrv": round(
                max(18, rng.gauss(58, 7)+(sleep-7)*4),
                1,
            ),
        })

    h = pd.DataFrame(health)

    a = pd.DataFrame(activities).sort_values(
        "started_at",
        ascending=False,
    )

    monthly = (
        h.assign(
            month=h.calendar_date.dt.to_period("M").dt.to_timestamp()
        )
        .groupby("month", as_index=False)
        .agg(
            observed_days=("calendar_date", "count"),
            days_with_steps=("steps", "count"),
            nights_with_sleep=("sleep_hours", "count"),
            total_steps=("steps", "sum"),
            average_steps=("steps", "mean"),
            average_resting_hr=("resting_hr", "mean"),
            average_stress=("stress", "mean"),
            average_sleep_hours=("sleep_hours", "mean"),
            average_sleep_score=("sleep_score", "mean"),
            average_battery_max=("battery_max", "mean"),
            average_battery_min=("battery_min", "mean"),
            average_calories=("calories", "mean"),
        )
        .round(2)
        .sort_values("month", ascending=False)
    )

    coverage = pd.DataFrame([
        {
            "dataset": name,
            "requests": 365,
            "stored": 365,
            "empty": 0,
            "failed": 0,
            "unavailable": 0,
        }
        for name in [
            "daily_summaries",
            "sleep_summaries",
            "hrv_summaries",
        ]
    ])

    inventory = pd.DataFrame([{
        "activities": len(a),
        "responses": 1095,
        "files": 0,
        "checkpoints": 1095,
        "database_size": "In memory",
    }])

    measurements = pd.DataFrame([{
        "observed_dates": len(h),
        "first_date": h.calendar_date.min().date(),
        "latest_date": h.calendar_date.max().date(),
        "steps_days": h.steps.count(),
        "resting_hr_days": h.resting_hr.count(),
        "stress_days": h.stress.count(),
        "sleep_nights": h.sleep_hours.count(),
        "sleep_score_nights": h.sleep_score.count(),
        "battery_days": h.battery_max.count(),
    }])

    ingestion = pd.DataFrame([
        {
            "dataset": name,
            "request_key": "synthetic",
            "status": "success",
            "attempt_count": 1,
            "last_attempted_at": pd.Timestamp(today),
            "completed_at": pd.Timestamp(today),
        }
        for name in coverage.dataset
    ])

    return {
        "health": h,
        "activities": a,
        "monthly": monthly,
        "coverage": coverage,
        "inventory": inventory,
        "measurements": measurements,
        "ingestion": ingestion,
    }
