"use strict";

const $ = id => document.getElementById(id);

const token = location.hash.substring(1) ||
    sessionStorage.getItem("garmin-dashboard-token");

if (token) {
    sessionStorage.setItem("garmin-dashboard-token", token);
    window.history.replaceState(null, "", "/");
}

let mode = localStorage.getItem("pulse-mode") === "personal"
    ? "personal" : "demo";

let page = "dashboard";
let data = null;
let generation = 0;
let controller = null;
let syncHistory = [];
let syncing = false;
let statusTimer = null;

const navigation = [
    ["OVERVIEW", [
        ["dashboard", "Dashboard"]
    ]],
    ["HEALTH", [
        ["health", "Daily Health"],
        ["heart", "Heart Rate"],
        ["hrv", "HRV"],
        ["sleep", "Sleep"],
        ["stress", "Stress"],
        ["battery", "Body Battery"]
    ]],
    ["ACTIVITIES", [
        ["activities", "All Activities"],
        ["running", "Running"],
        ["monthly", "Monthly Statistics"]
    ]],
    ["DATA MANAGEMENT", [
        ["inventory", "Data Inventory"],
        ["coverage", "Data Coverage"],
        ["measurements", "Measurement Coverage"],
        ["ingestion", "Ingestion Status"],
        ["history", "Sync History"]
    ]],
    ["SYSTEM", [
        ["settings", "Settings"],
        ["diagnostics", "Diagnostics"]
    ]]
];

const fields = {
    steps: {
        title:"Steps", unit:"", color:"#2563eb",
        names:["steps","total_steps","step_count","steps_total","daily_steps"]
    },
    heart: {
        title:"Resting Heart Rate", unit:"bpm", color:"#dc2626",
        names:["resting_heart_rate","resting_hr","resting_heart_rate_bpm",
               "resting_hr_bpm","rhr","restingheartrate"]
    },
    avgHeart: {
        title:"Average Heart Rate", unit:"bpm", color:"#e85d75",
        names:["average_heart_rate","avg_heart_rate","avg_hr","average_hr",
               "avg_heart_rate_bpm","average_heart_rate_bpm","avg_hr_bpm"]
    },
    hrv: {
        title:"HRV", unit:"ms", color:"#7c3aed",
        names:["hrv","hrv_ms","average_hrv","avg_hrv","hrv_avg",
               "last_night_avg_hrv","hrv_last_night_avg",
               "hrv_last_night_avg_ms","hrv_avg_ms",
               "last_night_hrv","hrv_weekly_avg"]
    },
    sleep: {
        title:"Sleep Duration", unit:"h", color:"#4f46e5",
        names:["sleep_hours","sleep_duration_hours","total_sleep_hours",
               "sleep_seconds","sleep_duration_seconds",
               "total_sleep_seconds","sleep_time_seconds",
               "sleep_time_in_seconds","sleep_duration_sec",
               "sleep_minutes","sleep_duration_minutes"]
    },
    sleepScore: {
        title:"Sleep Score", unit:"/100", color:"#6366f1",
        names:["sleep_score","overall_sleep_score","sleep_score_overall"]
    },
    stress: {
        title:"Average Stress", unit:"", color:"#ea580c",
        names:["average_stress","avg_stress","stress","stress_avg",
               "average_stress_level","avg_stress_level","stress_average"]
    },
    battery: {
        title:"Body Battery", unit:"/100", color:"#059669",
        names:["body_battery","body_battery_high","body_battery_highest",
               "body_battery_max","body_battery_most_recent_value",
               "body_battery_at_wake_time","body_battery_end"]
    },
    calories: {
        title:"Calories", unit:"kcal", color:"#d97706",
        names:["calories","total_calories","total_kilocalories",
               "total_kcal","calories_total","total_calories_kcal"]
    }
};

const activityFields = {
    name:["activity_name","name","activityname"],
    type:["activity_type","activity_type_key","type_key",
          "activity_type_name","sport_type","type","sport"],
    km:["distance_km","total_distance_km"],
    meters:["distance_m","distance_meters","distance_metres"],
    duration:["duration_seconds","duration_s","duration_sec",
              "elapsed_duration_seconds","moving_duration_seconds"],
    hr:["average_heart_rate","avg_heart_rate","average_hr",
        "avg_hr","avg_hr_bpm","average_hr_bpm","avg_heart_rate_bpm"]
};

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, c => ({
        "&":"&amp;", "<":"&lt;", ">":"&gt;",
        '"':"&quot;", "'":"&#39;"
    })[c]);
}

function formatNumber(value, digits=1) {
    if (value === null || value === undefined ||
        !Number.isFinite(Number(value))) return "—";

    return Number(value).toLocaleString(undefined, {
        maximumFractionDigits:digits
    });
}

function numeric(value) {
    if (value === null || value === undefined || value === "") return null;
    const result = Number(value);
    return Number.isFinite(result) ? result : null;
}

function lookup(row, aliases) {
    if (!row) return null;
    const columns = Object.keys(row);

    for (const alias of aliases) {
        const key = columns.find(k => k.toLowerCase() === alias);
        if (key && row[key] !== null) return row[key];
    }

    return null;
}

function metric(row, name) {
    const field = fields[name];

    for (const alias of field.names) {
        const value = numeric(lookup(row,[alias]));
        if (value === null) continue;

        if (name === "sleep") {
            if (/seconds|_sec$/.test(alias)) return value / 3600;
            if (/minutes/.test(alias)) return value / 60;
        }

        return value;
    }

    return null;
}

function average(values) {
    const valid = values.filter(v => v !== null && Number.isFinite(v));
    return valid.length
        ? valid.reduce((a,b) => a+b,0) / valid.length
        : null;
}

function sum(values) {
    const valid = values.filter(v => v !== null && Number.isFinite(v));
    return valid.length ? valid.reduce((a,b) => a+b,0) : null;
}

function duration(seconds) {
    if (seconds === null) return "—";
    const minutes = Math.round(seconds / 60);
    return `${Math.floor(minutes/60)}h ${minutes%60}m`;
}

function sleepTime(hours) {
    return hours === null ? "—" : duration(hours * 3600);
}

function pace(seconds, km) {
    if (seconds === null || !km) return "—";
    const s = Math.round(seconds / km);
    return `${Math.floor(s/60)}:${String(s%60).padStart(2,"0")}`;
}

function view(key) {
    return data?.views?.[key] || {
        columns:[], rows:[], date:null, truncated:false
    };
}

function distance(row) {
    const km = numeric(lookup(row,activityFields.km));
    if (km !== null) return km;
    const meters = numeric(lookup(row,activityFields.meters));
    return meters === null ? null : meters / 1000;
}

function showMessage(text, error=false) {
    $("message").hidden = !text;
    $("message").textContent = text || "";
    $("message").className = error ? "error" : "";
}

async function api(path, options={}) {
    const response = await fetch(path,{
        ...options,
        headers:{
            "X-Dashboard-Token":token || "",
            ...(options.headers || {})
        }
    });

    const result = await response.json();

    if (!response.ok && response.status !== 409) {
        throw new Error(result.error || `HTTP ${response.status}`);
    }

    return result;
}

function buildMenu() {
    $("navigation").innerHTML = "";

    for (const [group, items] of navigation) {
        const heading = document.createElement("h3");
        heading.textContent = group;
        $("navigation").append(heading);

        for (const [key,name] of items) {
            const button = document.createElement("button");
            button.textContent = name;
            button.dataset.page = key;
            button.onclick = () => {
                page = key;
                render();
            };
            $("navigation").append(button);
        }
    }
}

function card(label,value,unit,note,color="#2563eb") {
    return `
        <article class="card" style="--accent:${color}">
            <div class="label">${escapeHTML(label)}</div>
            <strong>${escapeHTML(value)}
                <em>${escapeHTML(unit)}</em>
            </strong>
            <small>${escapeHTML(note)}</small>
        </article>`;
}

function panel(title,body) {
    return `<article class="panel">
        <h2>${escapeHTML(title)}</h2>${body}
    </article>`;
}

function empty(text) {
    return `<div class="empty">${escapeHTML(text)}</div>`;
}

function series(name) {
    const health = view("health");

    if (!health.date) return [];

    return health.rows
        .map(r => ({
            date:String(r[health.date] || "").slice(0,10),
            value:metric(r,name)
        }))
        .filter(p => p.date && Number.isFinite(Date.parse(p.date)))
        .sort((a,b) => a.date.localeCompare(b.date));
}

function chart(title,points,color="#2563eb",unit="") {
    const good = points.filter(p => p.value !== null);

    if (!good.length) {
        return panel(title,empty("No measurements available."));
    }

    const width = 600, height = 235;
    const left = 62, right = 580, top = 16, bottom = 201;

    let min = Math.min(...good.map(p => p.value));
    let max = Math.max(...good.map(p => p.value));

    const pad = Math.max((max-min) * .15, .5);
    min = Math.max(0,min-pad);
    max += pad;

    const dates = points.map(p => Date.parse(p.date));
    const first = Math.min(...dates);
    const last = Math.max(...dates);

    const x = d => last === first
        ? (left+right)/2
        : left + (Date.parse(d)-first)/(last-first)*(right-left);

    const y = v => bottom - (v-min)/(max-min)*(bottom-top);

    let svg = "";
    let path = "";
    let previous = null;

    for (let i=0; i<=4; i++) {
        const v = min+(max-min)*i/4;

        svg += `<line x1="${left}" y1="${y(v)}"
            x2="${right}" y2="${y(v)}" stroke="#e7edf4"/>
            <text x="${left-10}" y="${y(v)+4}"
            text-anchor="end">${formatNumber(v)}</text>`;
    }

    for (const p of points) {
        if (p.value === null) {
            previous = null;
            continue;
        }

        const gap = previous &&
            Date.parse(p.date)-Date.parse(previous) > 129600000;

        path += `${!previous || gap ? "M" : "L"}${x(p.date)},${y(p.value)} `;
        previous = p.date;
    }

    svg += `<path d="${path}" fill="none" stroke="${color}"
        stroke-width="2.5" stroke-linecap="round"
        stroke-linejoin="round"/>`;

    for (const p of good) {
        svg += `<circle cx="${x(p.date)}" cy="${y(p.value)}"
            r="${good.length>90 ? 2 : 3.5}" fill="${color}">
            <title>${escapeHTML(p.date)}: ${formatNumber(p.value,2)}
            ${escapeHTML(unit)}</title></circle>`;
    }

    const labels = [...new Set([
        points[0].date,
        points[Math.floor(points.length/2)].date,
        points[points.length-1].date
    ])];

    for (const date of labels) {
        const anchor = x(date)<100 ? "start" :
            x(date)>530 ? "end" : "middle";

        svg += `<text x="${x(date)}" y="225" text-anchor="${anchor}">
            ${escapeHTML(date)}</text>`;
    }

    return panel(title,`
        <svg class="chart" viewBox="0 0 ${width} ${height}"
            role="img" aria-label="${escapeHTML(title)}">
            ${svg}
        </svg>
        <small>${good.length} measurements · Average:
            ${formatNumber(average(good.map(p=>p.value)),2)}
            ${escapeHTML(unit)}
        </small>`);
}

function createTable(title, rows, columns=null) {
    const container = document.createElement("article");
    container.className = "panel";

    if (!rows.length) {
        container.innerHTML = `<h2>${escapeHTML(title)}</h2>` +
            empty("No records available for the selected period.");
        return container;
    }

    const keys = columns || Object.keys(rows[0]);
    let sorted = [...rows];
    let tablePage = 0;
    let direction = 1;
    let lastSort = null;

    container.innerHTML = `
        <h2>${escapeHTML(title)}</h2>
        <div class="table-tools">
            <input type="search" placeholder="Search records..."
                aria-label="Search records">
            <small class="count"></small>
        </div>
        <div class="table-wrap">
            <table><thead></thead><tbody></tbody></table>
        </div>
        <div class="table-tools" style="margin-top:14px">
            <button class="prev">Previous</button>
            <small class="page"></small>
            <button class="next">Next</button>
        </div>`;

    const search = container.querySelector("input");
    const head = container.querySelector("thead");
    const body = container.querySelector("tbody");

    function draw() {
        const term = search.value.toLowerCase();

        const filtered = sorted.filter(row =>
            keys.some(key =>
                String(row[key] ?? "").toLowerCase().includes(term)
            )
        );

        const pages = Math.max(1,Math.ceil(filtered.length/20));
        tablePage = Math.max(0,Math.min(tablePage,pages-1));

        body.innerHTML = filtered.slice(
            tablePage*20,tablePage*20+20
        ).map(row =>
            "<tr>"+keys.map(key =>
                `<td>${escapeHTML(row[key] ?? "—")}</td>`
            ).join("")+"</tr>"
        ).join("");

        container.querySelector(".count").textContent =
            `${filtered.length.toLocaleString()} records`;

        container.querySelector(".page").textContent =
            `Page ${tablePage+1} of ${pages}`;

        container.querySelector(".prev").disabled = tablePage === 0;
        container.querySelector(".next").disabled = tablePage >= pages-1;
    }

    const tr = document.createElement("tr");

    for (const key of keys) {
        const th = document.createElement("th");
        th.textContent = key.replaceAll("_"," ");

        th.onclick = () => {
            direction = lastSort === key ? -direction : 1;
            lastSort = key;

            sorted.sort((a,b) => String(a[key] ?? "").localeCompare(
                String(b[key] ?? ""),undefined,{numeric:true}
            )*direction);

            tablePage = 0;
            draw();
        };

        tr.append(th);
    }

    head.append(tr);

    search.oninput = () => { tablePage=0; draw(); };
    container.querySelector(".prev").onclick = () => {
        tablePage--; draw();
    };
    container.querySelector(".next").onclick = () => {
        tablePage++; draw();
    };

    draw();
    return container;
}

function activityCards(rows) {
    const km = sum(rows.map(distance));

    const seconds = sum(rows.map(r =>
        numeric(lookup(r,activityFields.duration))
    ));

    const paired = rows.filter(r =>
        distance(r)>0 &&
        numeric(lookup(r,activityFields.duration))>0
    );

    const pairedKm = sum(paired.map(distance));

    const pairedSeconds = sum(paired.map(r =>
        numeric(lookup(r,activityFields.duration))
    ));

    return `<div class="metrics">
        ${card("Activities",formatNumber(rows.length),"",
            "Selected period","#2563eb")}
        ${card("Total distance",formatNumber(km,2),"km",
            "Recognized distance fields","#059669")}
        ${card("Total duration",duration(seconds),"",
            "Recognized duration fields","#7c3aed")}
        ${card("Aggregate pace",pace(pairedSeconds,pairedKm),
            "min/km","Duration ÷ distance","#dc2626")}
    </div>`;
}

function activityTable(rows) {
    const date = view("activities").date;

    return createTable("Activities",rows.map(r => ({
        date:date ? String(r[date] ?? "").slice(0,10) : "—",
        activity:lookup(r,activityFields.name),
        type:lookup(r,activityFields.type),
        distance_km:formatNumber(distance(r),2),
        duration:duration(numeric(lookup(r,activityFields.duration))),
        pace_min_km:pace(
            numeric(lookup(r,activityFields.duration)),distance(r)
        ),
        average_hr:lookup(r,activityFields.hr)
    })));
}

function renderDashboard() {
    const content = $("content");
    const available = Object.keys(fields).filter(name =>
        series(name).some(p => p.value !== null)
    );

    const cards = available.map(name => {
        const f = fields[name];
        const values = series(name).filter(p=>p.value!==null);
        const latest = values[values.length-1];

        return card(
            f.title,
            name === "sleep"
                ? sleepTime(latest.value)
                : formatNumber(latest.value),
            name === "sleep" ? "" : f.unit,
            "Latest · "+latest.date,
            f.color
        );
    });

    const activities = view("activities").rows;

    cards.push(card(
        "Activities",formatNumber(activities.length),"",
        "Selected records","#0f766e"
    ));

    content.innerHTML = `
        <div class="metrics">${cards.join("")}</div>
        <div class="charts">
            ${available.map(name=>chart(
                fields[name].title,
                series(name),
                fields[name].color,
                fields[name].unit
            )).join("")}
        </div>`;

    if (!available.length) {
        content.insertAdjacentHTML("afterbegin",panel(
            "Health measurements",
            empty("No recognized measurements. Check Diagnostics for the actual database columns.")
        ));
    }

    if (activities.length) {
        content.append(activityTable(activities.slice(0,20)));
    }
}

function renderMetric(name) {
    const f = fields[name];
    const values = series(name);
    const valid = values.filter(p => p.value !== null);
    const content = $("content");

    if (!valid.length) {
        content.innerHTML = panel(f.title,
            empty("No recognized measurement available. Check Diagnostics."));
        return;
    }

    const numbers = valid.map(p=>p.value);
    const latest = valid[valid.length-1];

    const fmt = v => name === "sleep"
        ? sleepTime(v) : formatNumber(v,2);

    const unit = name === "sleep" ? "" : f.unit;

    content.innerHTML = `
        <div class="metrics">
            ${card("Latest",fmt(latest.value),unit,latest.date,f.color)}
            ${card("Average",fmt(average(numbers)),unit,
                "Selected period",f.color)}
            ${card("Minimum",fmt(Math.min(...numbers)),unit,
                "Selected period",f.color)}
            ${card("Maximum",fmt(Math.max(...numbers)),unit,
                "Selected period",f.color)}
        </div>
        ${chart(f.title,values,f.color,f.unit)}`;

    content.append(createTable("Measurement history",
        valid.slice().reverse().map(p=>({
            date:p.date,
            measurement:fmt(p.value),
            unit:unit
        }))
    ));
}

function render() {
    const selected = navigation.flatMap(g=>g[1])
        .find(item=>item[0]===page);

    $("title").textContent = selected?.[1] || "Dashboard";

    $("subtitle").textContent = mode === "demo"
        ? "Synthetic data · Isolated demonstration environment"
        : "Personal data · Local PostgreSQL database";

    document.querySelectorAll("nav button").forEach(button=>{
        button.classList.toggle("active",button.dataset.page===page);
    });

    $("range").disabled = [
        "inventory","coverage","measurements","ingestion",
        "history","settings","diagnostics"
    ].includes(page);

    const content = $("content");
    content.replaceChildren();

    if (!data) {
        content.innerHTML = panel("Loading",
            empty("Reading local data..."));
        return;
    }

    if (page === "dashboard") {
        renderDashboard();
        return;
    }

    if (["heart","hrv","sleep","stress","battery"].includes(page)) {
        renderMetric(page);
        return;
    }

    if (page === "activities" || page === "running") {
        const running = page === "running";

        const rows = view("activities").rows.filter(r =>
            !running || /run|jogg/i.test(
                String(lookup(r,activityFields.type) || "")
            )
        );

        content.innerHTML = activityCards(rows);

        const date = view("activities").date;

        if (date && rows.length) {
            const totals = {};

            for (const row of rows) {
                const d = String(row[date] || "").slice(0,10);
                const km = distance(row);

                if (km !== null && Number.isFinite(Date.parse(d))) {
                    totals[d] = (totals[d] || 0)+km;
                }
            }

            const points = Object.keys(totals).sort().map(d=>({
                date:d,value:totals[d]
            }));

            if (points.length) {
                content.insertAdjacentHTML("beforeend",chart(
                    running ? "Running distance" : "Activity distance",
                    points,"#059669","km"
                ));
            }
        }

        content.append(activityTable(rows));

        if (mode === "personal") {
            content.append(createTable("Original database columns",rows));
        }

        return;
    }

    if (page === "history") {
        if (mode === "demo") {
            content.innerHTML = panel("Synchronization",
                empty("Demo Mode does not synchronize with Garmin Connect."));
        } else {
            content.append(createTable(
                "Dashboard synchronization history",syncHistory
            ));
        }
        return;
    }

    if (page === "settings") {
        content.innerHTML = panel("Synchronization settings",`
            <p>The Get Latest Data button runs your existing
            Garmin recent-wellness synchronization command.</p>

            <p style="margin-top:18px">
                <label class="toggle">
                    <input id="includeActivities" type="checkbox">
                    Also import activity summaries
                </label>
            </p>

            <p>This additionally runs the existing
            <code>garmin import activities</code> command.
            Its import scope is determined by your existing CLI.</p>

            <p style="margin-top:20px">
                Dashboard address: ${escapeHTML(location.origin)}
            </p>
            <p>Data source: ${escapeHTML(mode)}</p>
            <p>Dashboard history is stored locally on your Mac.</p>
            <p>No background synchronization schedule is enabled.</p>
        `);

        $("includeActivities").checked =
            localStorage.getItem("pulse-activities")==="yes";

        $("includeActivities").onchange = e=>{
            localStorage.setItem(
                "pulse-activities",e.target.checked?"yes":"no"
            );
        };

        return;
    }

    if (page === "diagnostics") {
        const rows = Object.entries(data.views).map(([key,v])=>({
            view:key,
            records:v.rows.length,
            date_column:v.date || "Not detected",
            row_limit_reached:v.truncated ? "Yes" : "No",
            available_columns:v.columns.join(", ")
        }));

        content.append(createTable("Discovered database structure",rows));

        if (Object.keys(data.errors).length) {
            content.append(createTable(
                "Connection and view errors",
                Object.entries(data.errors).map(([key,error])=>({
                    view:key,error
                }))
            ));
        }

        return;
    }

    const selectedView = view(page);

    if (data.errors[page]) {
        content.innerHTML = panel(
            "Unable to read view",
            empty(data.errors[page])
        );
    } else {
        content.append(createTable(
            selected?.[1] || page,
            selectedView.rows,
            selectedView.columns
        ));
    }
}

async function load() {
    const request = ++generation;
    const currentMode = mode;

    if (controller) controller.abort();
    controller = new AbortController();

    data = null;
    render();

    $("demo").checked = mode === "demo";
    $("banner").hidden = mode !== "demo";

    $("connection").textContent = mode === "demo"
        ? "Synthetic data" : "Connecting to PostgreSQL...";

    $("sync").textContent = mode === "demo"
        ? "↻ Refresh Demo Data"
        : syncing ? "Synchronizing..." : "↻ Get Latest Data";

    $("sync").disabled = syncing && mode === "personal";

    try {
        const result = await api(
            `/api/data?mode=${mode}&days=${$("range").value}`,
            {signal:controller.signal}
        );

        if (request !== generation || currentMode !== mode) return;

        data = result;

        $("connection").textContent = mode === "demo"
            ? "● Demo Mode"
            : result.connected
                ? "● PostgreSQL connected"
                : "● Database unavailable";

        $("connection").style.color = mode === "demo"
            ? "#b45309"
            : result.connected ? "#047857" : "#b91c1c";

        if (Object.keys(result.errors).length) {
            showMessage(
                Object.values(result.errors)[0]+
                " Open Diagnostics for details.",true
            );
        } else if (Object.values(result.views).some(v=>v.truncated)) {
            showMessage("One or more views reached the 10,000-row display limit.");
        }

        render();

    } catch (error) {
        if (error.name !== "AbortError" && request===generation) {
            showMessage(error.message,true);
            $("content").innerHTML = panel(
                "Dashboard unavailable",
                empty("Check the Terminal running the dashboard.")
            );
        }
    }
}

async function checkStatus() {
    if (mode !== "personal") return;

    const requestMode = generation;

    try {
        const result = await api("/api/status");

        if (mode !== "personal" || requestMode !== generation) return;

        const previous = syncing;
        syncing = result.job.running;
        syncHistory = result.history;

        $("sync").disabled = syncing;
        $("demo").disabled = syncing;
        $("progress").hidden = !syncing;

        $("stage").textContent = result.job.stage;
        $("sync").textContent = syncing
            ? "Synchronizing..." : "↻ Get Latest Data";

        const last = syncHistory.find(r=>r.status==="completed");

        $("lastSync").textContent = last
            ? "Last successful dashboard sync: "+
                new Date(last.finished).toLocaleString()
            : "No successful dashboard sync recorded yet";

        if (previous && !syncing) {
            await load();

            if (mode==="personal") {
                showMessage(
                    result.job.message || "Synchronization finished.",
                    result.job.result !== "completed"
                );
            }
        }

        if (page === "history") render();

    } catch (error) {
        if (mode==="personal") showMessage(error.message,true);
    } finally {
        if (mode==="personal") {
            clearTimeout(statusTimer);
            statusTimer=setTimeout(checkStatus,syncing?2000:10000);
        }
    }
}

$("sync").onclick = async ()=>{
    if (mode === "demo") {
        showMessage("");
        await load();
        if (mode==="demo") {
            showMessage("Synthetic demonstration data refreshed.");
        }
        return;
    }

    if (syncing) return;

    syncing=true;
    $("sync").disabled=true;
    $("demo").disabled=true;
    $("progress").hidden=false;
    $("stage").textContent="Preparing synchronization...";
    showMessage("");

    try {
        await api("/api/personal/sync",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                mode:"personal",
                activities:localStorage.getItem("pulse-activities")==="yes"
            })
        });

        clearTimeout(statusTimer);
        await checkStatus();

    } catch (error) {
        syncing=false;
        $("sync").disabled=false;
        $("demo").disabled=false;
        $("progress").hidden=true;
        showMessage(error.message,true);
    }
};

$("demo").onchange = async event=>{
    if (syncing) {
        event.target.checked=mode==="demo";
        return;
    }

    mode=event.target.checked?"demo":"personal";
    localStorage.setItem("pulse-mode",mode);

    clearTimeout(statusTimer);
    syncHistory=[];
    data=null;
    $("content").replaceChildren();
    $("progress").hidden=true;
    $("lastSync").textContent=mode==="demo"
        ? "No Garmin connection required" : "Checking sync history...";

    showMessage("");
    await load();

    if (mode==="personal") checkStatus();
};

$("range").onchange=()=>{
    showMessage("");
    load();
};

$("refresh").onclick=()=>{
    showMessage("");
    load();
};

buildMenu();

$("lastSync").textContent=mode==="demo"
    ? "No Garmin connection required"
    : "Checking sync history...";

load().then(()=>{
    if (mode==="personal") checkStatus();
});
