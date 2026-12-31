"""Garmin Pulse — local-first Streamlit analytics."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from garmin_pulse.dashboard.database import (
    check_connection,
    describe_error,
    read_view,
)
from garmin_pulse.dashboard.demo import generate_demo
from garmin_pulse.dashboard.synchronization import (
    ALLOWED,
    synchronize,
)


st.set_page_config(
    page_title="Garmin Pulse",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

TODAY = date.today()

BLUE = "#2563EB"
RED = "#DC2626"
GREEN = "#059669"
PURPLE = "#7C3AED"
ORANGE = "#EA580C"
CYAN = "#0891B2"

METRICS = {
    "steps": ("Steps", "", BLUE),
    "resting_hr": ("Resting heart rate", "bpm", RED),
    "sleep_hours": ("Sleep duration", "h", PURPLE),
    "sleep_score": ("Sleep score", "/100", PURPLE),
    "stress": ("Stress", "/100", ORANGE),
    "battery_max": ("Body Battery high", "/100", GREEN),
    "battery_min": ("Body Battery low", "/100", CYAN),
    "battery_range": ("Body Battery range", "pts", GREEN),
    "calories": ("Calories", "kcal", ORANGE),
    "sleep_hr": ("Sleeping heart rate", "bpm", RED),
    "hrv": ("HRV", "ms", PURPLE),
}


@st.cache_data(show_spinner=False)
def demo_data(today):
    return generate_demo(today)


def number(value, decimals=0):
    if value is None or pd.isna(value):
        return "—"

    value = float(value)

    if not math.isfinite(value):
        return "—"

    return f"{value:,.{decimals}f}"


def hours(value):
    if value is None or pd.isna(value):
        return "—"

    minutes = round(float(value)*60)

    return f"{minutes//60}h {minutes%60:02d}m"


def pace(minutes, km):
    if (
        pd.isna(minutes)
        or pd.isna(km)
        or km <= 0
        or minutes <= 0
    ):
        return "—"

    seconds = round(minutes/km*60)

    return f"{seconds//60}:{seconds%60:02d}"


def format_metric(key, value):
    if pd.isna(value):
        return "—"

    if key == "sleep_hours":
        return hours(value)

    unit = METRICS[key][1]

    decimals = 1 if key in ("hrv", "sleep_hr", "resting_hr") else 0

    return f"{number(value, decimals)} {unit}".strip()


def render_chart(fig):
    fig.update_layout(
        height=330,
        margin=dict(l=12, r=12, b=16, t=28),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
        font=dict(size=12),
    )

    fig.update_xaxes(
        showgrid=False,
        title=None,
    )

    fig.update_yaxes(
        gridcolor="rgba(128,128,128,0.18)",
        zeroline=False,
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={
            "displaylogo": False,
            "scrollZoom": False,
        },
    )


def health_chart(frame, key, kind="line"):
    title, unit, color = METRICS[key]

    with st.container(border=True):
        st.subheader(title)

        if key not in frame or frame[key].dropna().empty:
            st.info("No measurements in this period.")
            return

        series = (
            frame.set_index("calendar_date")[key]
            .sort_index()
            .asfreq("D")
        )

        fig = go.Figure()

        if kind == "bar":
            fig.add_bar(
                x=series.index,
                y=series,
                name=title,
                marker_color=color,
                opacity=.8,
            )
        else:
            fig.add_scatter(
                x=series.index,
                y=series,
                name=title,
                mode="lines+markers" if len(series) < 90 else "lines",
                line=dict(color=color, width=2),
                connectgaps=False,
            )

        if series.count() >= 7:
            fig.add_scatter(
                x=series.index,
                y=series.rolling(7, min_periods=5).mean(),
                name="7-day average",
                mode="lines",
                line=dict(
                    color="#94A3B8",
                    width=2,
                    dash="dot",
                ),
            )

        fig.update_yaxes(title=unit)

        render_chart(fig)

        st.caption(
            f"{series.count():,} measurements · "
            f"Average: {format_metric(key, series.mean())}"
        )


def table(frame, name):
    st.dataframe(
        frame,
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        "Download CSV",
        data=frame.to_csv(index=False).encode("utf-8"),
        file_name=f"garmin-pulse-{name}.csv",
        mime="text/csv",
        key=f"download-{name}",
    )


def latest_metrics(frame, keys):
    for start in range(0, len(keys), 4):
        group = keys[start:start+4]
        columns = st.columns(len(group))

        for column, key in zip(columns, group):
            with column:
                with st.container(border=True):
                    title = METRICS[key][0]

                    valid = frame.dropna(subset=[key])

                    if valid.empty:
                        st.metric(title, "—")
                        st.caption("No measurements")
                        continue

                    latest = valid.iloc[-1]

                    st.metric(
                        title,
                        format_metric(key, latest[key]),
                    )

                    st.caption(
                        "Latest · "
                        + latest.calendar_date.strftime("%d %b %Y")
                    )


def metric_analysis(frame, key):
    title, _, _ = METRICS[key]

    if key not in frame:
        st.info(
            f"{title} is not yet exposed by your PostgreSQL "
            "analytical views."
        )
        return

    valid = frame.dropna(subset=[key])

    if valid.empty:
        st.info("No measurements for the selected period.")
        return

    columns = st.columns(4)

    values = [
        ("Latest", valid[key].iloc[-1]),
        ("Average", valid[key].mean()),
        ("Minimum", valid[key].min()),
        ("Maximum", valid[key].max()),
    ]

    for column, (label, value) in zip(columns, values):
        column.metric(label, format_metric(key, value))

    health_chart(
        frame,
        key,
        "bar" if key in ("steps", "calories", "sleep_hours") else "line",
    )

    st.subheader("Measurement history")

    table(
        valid[["calendar_date", key]].sort_values(
            "calendar_date",
            ascending=False,
        ),
        key,
    )


def monthly_from_health(frame):
    if frame.empty:
        return pd.DataFrame()

    result = (
        frame.assign(
            month=frame.calendar_date.dt.to_period("M").dt.to_timestamp()
        )
        .groupby("month", as_index=False)
        .agg(
            observed_days=("calendar_date", "count"),
            days_with_steps=("steps", "count"),
            nights_with_sleep=("sleep_hours", "count"),
            total_steps=("steps", lambda s: s.sum(min_count=1)),
            average_steps=("steps", "mean"),
            average_resting_hr=("resting_hr", "mean"),
            average_stress=("stress", "mean"),
            average_sleep_hours=("sleep_hours", "mean"),
            average_sleep_score=("sleep_score", "mean"),
            average_battery_max=("battery_max", "mean"),
            average_battery_min=("battery_min", "mean"),
            average_calories=("calories", "mean"),
        )
    )

    return result.round(2)


def activity_analysis(frame, page):
    if page != "All Activities":
        patterns = {
            "Running": r"run|jogg",
            "Walking": r"walk|hik",
            "Cycling": r"cycl|bik",
        }

        frame = frame[
            frame.sport.fillna("").str.contains(
                patterns[page],
                case=False,
                regex=True,
            )
        ].copy()

    if frame.empty:
        st.info("No activities for the selected period.")
        return

    if page == "All Activities":
        sports = sorted(frame.sport.dropna().unique())

        selected = st.multiselect(
            "Filter by sport",
            sports,
        )

        if selected:
            frame = frame[frame.sport.isin(selected)].copy()

    if frame.empty:
        st.info("No activities match the selected filters.")
        return

    distance = frame.distance_km.sum(min_count=1)
    duration = frame.duration_min.sum(min_count=1)

    paired = frame[
        (frame.distance_km > 0)
        & (frame.duration_min > 0)
    ]

    paired_km = paired.distance_km.sum(min_count=1)
    paired_minutes = paired.duration_min.sum(min_count=1)

    columns = st.columns(4)

    columns[0].metric("Activities", f"{len(frame):,}")
    columns[1].metric("Distance", f"{number(distance, 2)} km")
    columns[2].metric("Duration", hours(duration/60))

    if page in ("Running", "Walking"):
        columns[3].metric(
            "Aggregate pace",
            pace(paired_minutes, paired_km) + " min/km",
        )
    elif page == "Cycling":
        speed = (
            paired_km/(paired_minutes/60)
            if pd.notna(paired_minutes) and paired_minutes > 0
            else None
        )

        columns[3].metric(
            "Average speed",
            f"{number(speed, 1)} km/h",
        )
    else:
        columns[3].metric(
            "Activity calories",
            number(frame.calories.sum(min_count=1)),
        )

    dated = frame.dropna(subset=["started_at"]).copy()

    if not dated.empty:
        dated["day"] = dated.started_at.dt.normalize()

        grouped = (
            dated.groupby(
                ["day", "sport"],
                as_index=False,
                dropna=False,
            )["distance_km"]
            .sum(min_count=1)
        )

        left, right = st.columns(2)

        with left:
            with st.container(border=True):
                st.subheader("Distance by day")

                fig = px.bar(
                    grouped,
                    x="day",
                    y="distance_km",
                    color="sport",
                    labels={
                        "distance_km": "km",
                        "sport": "Sport",
                    },
                    color_discrete_sequence=[
                        BLUE, GREEN, PURPLE, ORANGE, CYAN
                    ],
                )

                render_chart(fig)

        with right:
            with st.container(border=True):
                st.subheader("Average activity heart rate")

                hr = dated.dropna(
                    subset=["average_hr"]
                ).sort_values("started_at")

                if hr.empty:
                    st.info("No activity heart-rate measurements.")
                else:
                    fig = px.scatter(
                        hr,
                        x="started_at",
                        y="average_hr",
                        color="sport",
                        labels={
                            "average_hr": "bpm",
                            "sport": "Sport",
                        },
                        color_discrete_sequence=[
                            RED, PURPLE, ORANGE, BLUE
                        ],
                    )

                    render_chart(fig)

        if page in ("Running", "Walking"):
            eligible = dated[
                (dated.distance_km > 0)
                & (dated.duration_min > 0)
            ].copy()

            if not eligible.empty:
                eligible["pace_min_km"] = (
                    eligible.duration_min/eligible.distance_km
                )

                with st.container(border=True):
                    st.subheader("Pace progression")

                    fig = px.scatter(
                        eligible,
                        x="started_at",
                        y="pace_min_km",
                        color="sport",
                        labels={"pace_min_km": "min/km"},
                    )

                    fig.update_yaxes(autorange="reversed")

                    render_chart(fig)

    st.subheader("Activity history")

    display = frame.copy()

    if page in ("Running", "Walking"):
        display["pace_min_km"] = [
            pace(m, d)
            for m, d in zip(
                display.duration_min,
                display.distance_km,
            )
        ]

    table(
        display.sort_values("started_at", ascending=False).round(2),
        "activities",
    )


def diagnostics():
    if demo:
        st.info("Demo Mode is isolated from PostgreSQL.")
        st.success("Synthetic data provider available.")

        frames = demo_data(TODAY)

        rows = [
            {
                "dataset": name,
                "records": len(frame),
                "columns": ", ".join(frame.columns),
            }
            for name, frame in frames.items()
        ]

        st.dataframe(pd.DataFrame(rows), hide_index=True)
        return

    st.subheader("Database connection")

    try:
        if check_connection():
            st.success("PostgreSQL connection and authentication passed.")
    except Exception as exc:
        st.error(describe_error(exc))
        return

    results = []

    for name in [
        "health",
        "activities",
        "monthly",
        "inventory",
        "coverage",
        "measurements",
        "ingestion",
        "latest",
    ]:
        try:
            frame = read_view(name)

            results.append({
                "view": name,
                "status": "OK",
                "records": len(frame),
                "columns": ", ".join(frame.columns),
            })

        except Exception as exc:
            results.append({
                "view": name,
                "status": describe_error(exc),
                "records": None,
                "columns": "",
            })

    st.dataframe(
        pd.DataFrame(results),
        hide_index=True,
        width="stretch",
    )


with st.sidebar:
    st.title("❤️ Garmin Pulse")
    st.caption("LOCAL HEALTH ANALYTICS")

    demo = st.toggle(
        "Demo Mode",
        value=True,
        key="demo_mode",
    )

    if demo:
        st.warning("Synthetic data")
    else:
        st.caption("Personal PostgreSQL data")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Daily Health",
            "Heart Rate",
            "HRV",
            "Sleep",
            "Stress",
            "Body Battery",
            "Steps",
            "Calories",
            "All Activities",
            "Running",
            "Walking",
            "Cycling",
            "Monthly Statistics",
            "Data Inventory",
            "Dataset Coverage",
            "Measurement Coverage",
            "Ingestion Status",
            "Sync History",
            "Settings",
            "Diagnostics",
        ],
    )

    st.divider()

    selected_range = st.selectbox(
        "Date range",
        [
            "Today",
            "Last 7 days",
            "Last 30 days",
            "Last 90 days",
            "Last 180 days",
            "Last 365 days",
            "This year",
            "All available data",
            "Custom range",
        ],
        index=2,
    )

    start_date = None
    end_date = TODAY

    ranges = {
        "Today": 1,
        "Last 7 days": 7,
        "Last 30 days": 30,
        "Last 90 days": 90,
        "Last 180 days": 180,
        "Last 365 days": 365,
    }

    if selected_range in ranges:
        start_date = TODAY - timedelta(
            days=ranges[selected_range]-1
        )

    elif selected_range == "This year":
        start_date = date(TODAY.year, 1, 1)

    elif selected_range == "Custom range":
        custom = st.date_input(
            "Select dates",
            value=(TODAY-timedelta(days=29), TODAY),
            max_value=TODAY,
        )

        if len(custom) != 2:
            st.info("Select a start and end date.")
            st.stop()

        start_date, end_date = custom

    st.divider()

    with st.expander("Synchronization options"):
        sync_days = st.number_input(
            "Days to refresh",
            min_value=1,
            max_value=365,
            value=7,
        )

        datasets = st.multiselect(
            "Wellness datasets",
            sorted(ALLOWED),
            default=[
                "daily_summaries",
                "sleep_summaries",
            ],
        )

        include_activities = st.checkbox(
            "Also import activities",
            value=False,
        )

        st.caption(
            "Activity import uses the existing CLI and is not "
            "restricted by the wellness date range."
        )

    st.caption("Garmin Pulse · Local-first")


if demo:
    st.warning(
        "DEMO MODE — All displayed measurements are synthetic. "
        "No personal database or Garmin Connect requests are made."
    )


heading, extra = st.columns([4, 1])

with heading:
    st.title(page)

    st.caption(
        "Synthetic demonstration environment"
        if demo else
        "Personal health and activity analytics"
    )

with extra:
    refresh_requested = st.button(
        "↻ Get Latest Data",
        type="primary",
        disabled=demo or not datasets,
        width="stretch",
    )

    st.button(
        "Refresh view",
        width="stretch",
    )


if refresh_requested and not demo:
    try:
        check_connection()

        with st.status(
            "Synchronizing with Garmin…",
            expanded=True,
        ) as status:

            results = synchronize(
                days=int(sync_days),
                datasets=datasets,
                activities=include_activities,
                progress=st.write,
            )

            for message in results:
                st.write(message)

            status.update(
                label="Synchronization commands completed",
                state="complete",
                expanded=False,
            )

        st.success(
            "Synchronization commands completed. "
            "Check Dataset Coverage for individual request outcomes."
        )

        st.session_state.setdefault("sync_history", []).insert(
            0,
            {
                "time": datetime.now().isoformat(timespec="seconds"),
                "days": sync_days,
                "datasets": ", ".join(datasets),
                "activities": include_activities,
                "result": "Completed",
            },
        )

    except Exception as exc:
        message = (
            str(exc)
            if type(exc) is RuntimeError
            and str(exc).startswith((
                "Garmin wellness synchronization",
                "Another dashboard",
                "Wellness synchronization completed",
            ))
            else describe_error(exc)
        )

        st.error(message)

        st.session_state.setdefault("sync_history", []).insert(
            0,
            {
                "time": datetime.now().isoformat(timespec="seconds"),
                "days": sync_days,
                "datasets": ", ".join(datasets),
                "activities": include_activities,
                "result": "Failed or partially completed",
            },
        )


if page == "Diagnostics":
    diagnostics()
    st.stop()


if not demo:
    try:
        check_connection()

        st.sidebar.success("PostgreSQL connected")

    except Exception as exc:
        st.sidebar.error("PostgreSQL unavailable")
        st.error(describe_error(exc))

        st.info(
            "Open Diagnostics or check the existing Garmin Pulse "
            "database configuration. No synthetic fallback was applied."
        )

        st.stop()

    try:
        latest = read_view("latest")

        timestamp = latest.iloc[0]["last_success"]

        if pd.notna(timestamp):
            st.caption(
                "Latest successful ingestion checkpoint: "
                + timestamp.strftime("%d %b %Y · %H:%M %Z")
            )
        else:
            st.caption("No successful ingestion checkpoint recorded.")

    except Exception as exc:
        st.caption(
            "Ingestion timestamp unavailable: "
            + describe_error(exc)
        )


def get_frame(name):
    if demo:
        return demo_data(TODAY)[name].copy()

    try:
        return read_view(name)
    except Exception as exc:
        st.error(
            f"Unable to load {name}: {describe_error(exc)}"
        )
        st.stop()


def filter_dates(frame, column):
    if frame.empty:
        return frame.copy()

    result = frame.copy()

    dates = pd.to_datetime(
        result[column],
        errors="coerce",
    )

    mask = dates < pd.Timestamp(end_date) + pd.Timedelta(days=1)

    if start_date:
        mask &= dates >= pd.Timestamp(start_date)

    return result.loc[mask].copy()


if page == "Settings":
    st.subheader("Application settings")

    st.write("**Framework:** Streamlit")
    st.write("**Charts:** Plotly")
    st.write("**Database:** Existing Garmin Pulse PostgreSQL")
    st.write("**Hosting:** Localhost only")
    st.write("**Automatic scheduling:** Disabled")

    st.divider()

    st.subheader("Synchronization")

    st.write(f"Refresh period: **{sync_days} days**")
    st.write("Selected datasets: " + ", ".join(datasets))
    st.write(
        "Activity import: "
        + ("Enabled" if include_activities else "Disabled")
    )

    st.info(
        "Change synchronization settings in the sidebar. "
        "Settings apply to this Streamlit session."
    )

    st.stop()


if page == "Sync History":
    if demo:
        st.info("Synchronization is disabled in Demo Mode.")
    else:
        history = st.session_state.get("sync_history", [])

        if history:
            table(pd.DataFrame(history), "sync-history")
        else:
            st.info("No dashboard synchronization in this browser session.")

        st.caption(
            "Dashboard history is session-only. "
            "Persistent ingestion checkpoints are available "
            "under Ingestion Status."
        )

    st.stop()


if page == "Data Inventory":
    frame = get_frame("inventory")

    if frame.empty:
        st.info("No inventory information.")
        st.stop()

    row = frame.iloc[0]

    columns = st.columns(4)

    for column, key, label in zip(
        columns,
        ["activities", "responses", "files", "checkpoints"],
        ["Activities", "JSON responses", "Files", "Checkpoints"],
    ):
        with column:
            with st.container(border=True):
                st.metric(label, number(row[key]))

    st.metric("Database size", str(row["database_size"]))

    st.caption("Inventory covers the entire data source.")

    table(frame, "inventory")

    st.stop()


if page == "Dataset Coverage":
    frame = get_frame("coverage")

    if frame.empty:
        st.info("No ingestion checkpoints available.")
        st.stop()

    columns = st.columns(4)

    for column, key in zip(
        columns,
        ["stored", "empty", "failed", "unavailable"],
    ):
        column.metric(
            key.title(),
            number(frame[key].sum()),
        )

    fig = px.bar(
        frame,
        x="dataset",
        y=["stored", "empty", "failed", "unavailable"],
        color_discrete_map={
            "stored": GREEN,
            "empty": BLUE,
            "failed": RED,
            "unavailable": ORANGE,
        },
        labels={"value": "Requests"},
    )

    render_chart(fig)

    st.caption("Coverage includes all stored request checkpoints.")

    table(frame, "dataset-coverage")

    st.stop()


if page == "Measurement Coverage":
    frame = get_frame("measurements")

    if frame.empty:
        st.info("No measurement coverage available.")
        st.stop()

    row = frame.iloc[0]

    columns = st.columns(3)

    columns[0].metric("Observed dates", number(row.observed_dates))
    columns[1].metric("First date", str(row.first_date))
    columns[2].metric("Latest date", str(row.latest_date))

    fields = {
        "steps_days": "Steps",
        "resting_hr_days": "Resting HR",
        "stress_days": "Stress",
        "sleep_nights": "Sleep",
        "sleep_score_nights": "Sleep score",
        "battery_days": "Body Battery",
    }

    total = int(row.observed_dates or 0)

    if total:
        for field, label in fields.items():
            count = int(row[field] or 0)

            st.write(
                f"**{label}** — {count:,} / {total:,} "
                f"({count/total:.1%})"
            )

            st.progress(min(1.0, count/total))

    st.caption(
        "Percentages use observed dates, not the full calendar span."
    )

    table(frame, "measurement-coverage")

    st.stop()


if page == "Ingestion Status":
    frame = get_frame("ingestion")

    st.caption(
        "Most recent 2,000 checkpoint records, irrespective "
        "of the dashboard date selection."
    )

    if not frame.empty:
        selected_status = st.multiselect(
            "Filter by status",
            sorted(frame.status.dropna().unique()),
        )

        if selected_status:
            frame = frame[frame.status.isin(selected_status)]

    table(frame, "ingestion-status")

    st.stop()


if page in [
    "All Activities",
    "Running",
    "Walking",
    "Cycling",
]:
    activities = filter_dates(
        get_frame("activities"),
        "started_at",
    )

    activity_analysis(activities, page)

    st.stop()


if page == "HRV" and not demo:
    st.info(
        "Your ingestion engine supports HRV and HRV summaries, "
        "but analytics.daily_health does not yet expose HRV."
    )

    st.write(
        "A separate read-only analytical view is needed before "
        "personal HRV measurements can be displayed."
    )

    st.stop()


health = filter_dates(
    get_frame("health"),
    "calendar_date",
).sort_values("calendar_date")


if page == "Monthly Statistics":
    if selected_range == "All available data":
        monthly = get_frame("monthly").sort_values("month")
    else:
        monthly = monthly_from_health(health)

    if monthly.empty:
        st.info("No monthly measurements for this period.")
        st.stop()

    st.caption(
        "Partial months reflect only the selected dates. "
        "All available data uses analytics.monthly_health "
        "in Personal Mode."
    )

    left, right = st.columns(2)

    for column, key, title, color in [
        (left, "average_steps", "Average daily steps", BLUE),
        (right, "average_sleep_hours", "Average sleep hours", PURPLE),
    ]:
        with column:
            with st.container(border=True):
                st.subheader(title)

                fig = px.bar(
                    monthly,
                    x="month",
                    y=key,
                    color_discrete_sequence=[color],
                )

                render_chart(fig)

    table(
        monthly.sort_values("month", ascending=False),
        "monthly-statistics",
    )

    st.stop()


if page == "Dashboard":
    if health.empty:
        st.info(
            "No health measurements in this period. "
            "Try All available data or synchronize recent measurements."
        )
    else:
        latest_metrics(
            health,
            [
                "steps",
                "resting_hr",
                "sleep_hours",
                "sleep_score",
                "stress",
                "battery_max",
                "battery_min",
                "calories",
            ],
        )

        st.subheader("Health trends")

        left, right = st.columns(2)

        with left:
            health_chart(health, "steps", "bar")
            health_chart(health, "resting_hr")
            health_chart(health, "stress")

        with right:
            health_chart(health, "sleep_hours", "bar")
            health_chart(health, "battery_max")
            health_chart(health, "sleep_score")

    activities = filter_dates(
        get_frame("activities"),
        "started_at",
    )

    st.subheader("Activity overview")

    if activities.empty:
        st.info("No activities for the selected period.")
    else:
        columns = st.columns(4)

        columns[0].metric(
            "Activities",
            number(len(activities)),
        )

        columns[1].metric(
            "Distance",
            number(
                activities.distance_km.sum(min_count=1),
                2,
            )+" km",
        )

        columns[2].metric(
            "Duration",
            hours(
                activities.duration_min.sum(min_count=1)/60
            ),
        )

        columns[3].metric(
            "Activity calories",
            number(activities.calories.sum(min_count=1)),
        )

        st.subheader("Recent activities")

        st.dataframe(
            activities.head(15).round(2),
            width="stretch",
            hide_index=True,
        )

    st.stop()


if health.empty:
    st.info(
        "No health measurements for the selected date range. "
        "Try All available data."
    )

    st.stop()


if page == "Daily Health":
    st.caption(
        f"{len(health):,} observed dates in the selected period."
    )

    table(
        health.sort_values(
            "calendar_date",
            ascending=False,
        ).round(2),
        "daily-health",
    )

elif page == "Heart Rate":
    metric_analysis(health, "resting_hr")
    health_chart(health, "sleep_hr")

elif page == "Sleep":
    latest_metrics(
        health,
        ["sleep_hours", "sleep_score", "sleep_hr"],
    )

    health_chart(health, "sleep_hours", "bar")

    left, right = st.columns(2)

    with left:
        health_chart(health, "sleep_score")

    with right:
        health_chart(health, "sleep_hr")

    table(
        health[
            [
                "calendar_date",
                "sleep_hours",
                "sleep_score",
                "sleep_hr",
            ]
        ].sort_values("calendar_date", ascending=False).round(2),
        "sleep",
    )

elif page == "Body Battery":
    latest_metrics(
        health,
        ["battery_max", "battery_min", "battery_range"],
    )

    with st.container(border=True):
        st.subheader("Daily Body Battery range")

        battery = (
            health.set_index("calendar_date")
            .sort_index()
            .asfreq("D")
        )

        fig = go.Figure()

        fig.add_scatter(
            x=battery.index,
            y=battery.battery_max,
            name="Maximum",
            line=dict(color=GREEN, width=2),
        )

        fig.add_scatter(
            x=battery.index,
            y=battery.battery_min,
            name="Minimum",
            fill="tonexty",
            fillcolor="rgba(5,150,105,.12)",
            line=dict(color=CYAN, width=2),
        )

        fig.update_yaxes(range=[0, 100])

        render_chart(fig)

    table(
        health[
            [
                "calendar_date",
                "battery_max",
                "battery_min",
                "battery_range",
            ]
        ].sort_values("calendar_date", ascending=False),
        "body-battery",
    )

elif page in ["HRV", "Stress", "Steps", "Calories"]:
    key = {
        "HRV": "hrv",
        "Stress": "stress",
        "Steps": "steps",
        "Calories": "calories",
    }[page]

    metric_analysis(health, key)
