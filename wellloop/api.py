from __future__ import annotations

import asyncio
import csv
import hashlib
import io
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import (
    agents,
    ai,
    analytics,
    approvals,
    ask,
    experiments,
    graph_export,
    importing,
    migrations,
    pdf,
    relate_queries,
    tools,
)
from .config import get_settings
from .seed import build_demo
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
TRY_DIR = ROOT / "docs" / "try"  # in-browser WASM demo, served at /run
DEMO_DIR = ROOT / "docs" / "demo"


def _asset_version() -> str:
    """Fingerprint the browser assets so a deploy cannot be masked by a cache.

    Cloudflare's browser-cache setting can override the origin's Cache-Control,
    so the HTML points at /app.js?v=<hash> instead of relying on headers.
    """
    stamps = []
    for name in ("app.js", "styles.css", "graph.js", "graph3d.js"):
        try:
            stamps.append(f"{name}:{(WEB_DIR / name).stat().st_mtime_ns}")
        except OSError:
            continue
    return hashlib.sha1("|".join(stamps).encode()).hexdigest()[:10]


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if not settings.db_path.exists():
        build_demo(settings.db_path, person_id=settings.person_id)
    try:
        migrations.backup(settings.db_path)
    except Exception:  # noqa: BLE001 - a backup failure must not block startup
        pass
    app.state.settings = settings
    app.state.store = Store(settings.db_path)
    try:
        app.state.migration = migrations.apply(app.state.store._conn, settings.db_path)
    except Exception as error:  # noqa: BLE001 - degrade memory, keep the app usable
        app.state.migration = {"error": f"{type(error).__name__}: {error}"[:240]}
    yield
    app.state.store.close()


app = FastAPI(
    title="WellLoop",
    description="Personal wellness experiment OS on an embedded Relate graph",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def slash_redirects(request, call_next):
    """Send /run and /demo to their trailing-slash directories, and bare page
    names such as /graph or /today to the app's hash routes."""
    path = request.url.path
    if path in ("/run", "/demo"):
        return RedirectResponse(path + "/", status_code=308)
    if path in ("/try", "/try/"):
        # Older cached bundles pointed the Run iframe here; keep them working.
        return RedirectResponse("/run/", status_code=308)
    page = path.strip("/").lower()
    if page in ("today", "journal", "evidence", "experiments", "graph", "relate"):
        return RedirectResponse(f"/#{page}", status_code=308)
    return await call_next(request)


@app.middleware("http")
async def revalidate_static(request, call_next):
    """Make browsers re-check app.js and friends so fixes are never masked by cache."""
    response = await call_next(request)
    path = request.url.path
    if path.endswith((".js", ".css", ".html")) or path in ("", "/"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


class ExperimentDesign(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    hypothesis: str = Field(min_length=5, max_length=500)
    behaviour: str = ""
    baselineDays: int = Field(default=14, ge=1, le=90)
    interventionDays: int = Field(default=21, ge=1, le=120)
    startDate: str | None = None
    primaryOutcome: str = "sleep_onset_min"
    secondaryOutcome: str = "energy"
    confounders: list[str] = Field(default_factory=list)
    minN: int = Field(default=5, ge=2, le=60)


class CheckInIn(BaseModel):
    date: str
    status: Literal["done", "skipped", "unknown"]
    adherence: bool | None = None
    notes: str = ""


class ImportDayIn(BaseModel):
    date: str
    sleep: dict | None = None
    mood: dict | None = None
    habits: list[dict] = Field(default_factory=list)
    activity: list[dict] = Field(default_factory=list)


class ImportIn(BaseModel):
    person: str | None = None
    displayName: str | None = None
    days: list[ImportDayIn] = Field(default_factory=list)
    csv: str | None = None


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    intent: str | None = None


class CypherQuestionIn(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class CypherRunIn(BaseModel):
    cypher: str = Field(min_length=2, max_length=4000)
    limit: int = Field(default=50, ge=1, le=200)
    params: dict | None = None


def _store() -> Store:
    return app.state.store


def _person() -> str:
    return app.state.settings.person_id


def _store_label() -> str:
    path = Path(app.state.settings.db_path)
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def _relate_version() -> str:
    try:
        return version("relate-db")
    except Exception:  # pragma: no cover - metadata should exist
        return ""


def _safe_filename(name: str) -> str:
    cleaned = "".join(
        ch if ch.isalnum() or ch in "-_" else "-" for ch in str(name).lower()
    ).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned or "experiment"


def _fmt(value, digits: int = 0) -> str:
    if value is None:
        return "-"
    text = f"{float(value):.{digits}f}".rstrip("0").rstrip(".")
    return text or "0"


def _signed(value, digits: int = 0) -> str:
    if value is None:
        return "-"
    return f"{float(value):+.{digits}f}"


def experiment_markdown(value: dict, store_label: str) -> str:
    result = value.get("result") or {}
    phases = value.get("phasesDetail") or {}
    plan = value.get("plan") or {}
    confounders = value.get("confounders") or []

    days: list[dict] = []
    for name, phase in phases.items():
        for day in phase.get("days") or []:
            entry = dict(day)
            entry["phase"] = name
            days.append(entry)
    days.sort(key=lambda item: item.get("dayIndex") or 0)

    lines: list[str] = [
        f"# {value.get('name') or 'Experiment'}",
        "",
        f"> Generated by WellLoop on {date.today().isoformat()} from a local Relate "
        "graph. Synthetic data. Wellness self-observation, not medical advice.",
        "",
        f"**Status:** {value.get('status') or 'unknown'}  ",
        f"**Behaviour:** {value.get('behaviour') or '-'}  ",
        f"**Window:** {value.get('startDate') or '-'} to {value.get('endDate') or '-'}  ",
        f"**Primary outcome:** {value.get('primaryOutcome') or plan.get('primaryOutcome') or '-'}  ",
        f"**Secondary outcome:** {value.get('secondaryOutcome') or plan.get('secondaryOutcome') or '-'}  ",
        f"**Plan locked:** {(plan.get('lockedAt') or value.get('lockedAt') or '-')[:10]}",
        "",
        "## How to use this report",
        "",
        "- Keep it as a dated record of what you tried and what changed.",
        "- Share it with a clinician, coach or friend when you talk about sleep and energy.",
        "- Re-export after more days so you compare like with like.",
        "- Treat it as a personal observation, not a diagnosis.",
        "",
        "## At a glance",
        "",
        "| Metric | Value |",
        "| --- | --- |",
    ]
    glance = [
        ("Sleep onset change", f"{_signed(result.get('deltaOnsetMin'))} min"),
        ("Next-day energy", _signed(result.get("deltaEnergy"), 1)),
        ("Adherence", "-" if result.get("adherenceRate") is None else f"{round(result['adherenceRate'] * 100)}%"),
    ]
    if result.get("ciLow") is not None and result.get("ciHigh") is not None:
        glance.append(
            ("Likely range (sleep)", f"{_fmt(result.get('ciLow'))} to {_fmt(result.get('ciHigh'))} min")
        )
    for label, val in glance:
        lines.append(f"| {label} | {val} |")

    lines += ["", "## What the result says", ""]
    lines.append(result.get("summary") or "This experiment has not been evaluated yet.")

    lines += [
        "",
        "## Phase comparison",
        "",
        "| Phase | Window | Nights | Mean onset (min) | Mean energy | Missing | Done | Skipped | Unknown |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name in ("baseline", "intervention"):
        phase = phases.get(name) or {}
        adherence = phase.get("adherence") or {}
        lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    f"{phase.get('startDate') or '-'} to {phase.get('endDate') or '-'}",
                    str(phase.get("n") if phase.get("n") is not None else "-"),
                    _fmt(phase.get("meanOnset")),
                    _fmt(phase.get("meanEnergy"), 1),
                    str(phase.get("missingDays") if phase.get("missingDays") is not None else "-"),
                    str(adherence.get("done", 0)),
                    str(adherence.get("skipped", 0)),
                    str(adherence.get("unknown", 0)),
                ]
            )
            + " |"
        )

    lines += [
        "",
        "## Day-by-day evidence",
        "",
        "| Date | Phase | Sleep onset | Energy | Check-in | Confounders |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ]
    for day in days:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(day.get("date") or "-"),
                    str(day.get("phase") or "-"),
                    str(day.get("onsetTime") or _fmt(day.get("onsetMin"))),
                    _fmt(day.get("energy"), 1) if day.get("energy") is not None else "-",
                    str(day.get("checkIn") or "-"),
                    ", ".join(sorted(day.get("confounders") or [])) or "-",
                ]
            )
            + " |"
        )

    names = sorted(
        {(item.get("label") or item.get("name") or "").replace("_", " ") for item in confounders}
    )
    names = [name for name in names if name]
    lines += ["", "## Confounders in this window", ""]
    if names:
        lines.append(
            "These real-life events can move sleep or energy on their own: "
            + ", ".join(names)
            + "."
        )
    else:
        lines.append("No confounders were flagged in this window.")

    lines += [
        "",
        "## How this was computed",
        "",
        "WellLoop compares complete nights in the baseline window with complete nights "
        "in the intervention window. Missing nights are excluded, never scored as zero. "
        "The 95% interval is a bootstrap estimate, so a wide interval means the sample "
        "is still small.",
        "",
        "## Reproduce",
        "",
        f"- Store: `{store_label}`",
        f"- Experiment id: `{value.get('id') or '-'}`",
        "- App: `make demo`, then open the experiment and download the PDF report.",
        f"- JSON: `/api/export/experiment/{value.get('id')}.json`",
        f"- CSV: `/api/export/experiment/{value.get('id')}.csv`",
        "",
        "## Limits",
        "",
        "- Observational comparison in one person, not a controlled trial.",
        "- Sleep and energy are self-reported and noisy.",
        "- Travel, illness, late exercise and stress can all move the outcome.",
        "- A change in sleep timing is not proof that the behaviour caused it.",
        "",
        "_Synthetic data. Wellness self-observation, not medical advice._",
    ]
    return "\n".join(lines)


@app.get("/api/health")
async def health() -> dict:
    store = _store()
    nodes = store.execute_one("MATCH (n) WHERE NOT n:SchemaVersion RETURN count(*) AS n") or {"n": 0}
    rels = store.execute_one("MATCH ()-[r]->() RETURN count(*) AS n") or {"n": 0}
    return {
        "status": "ok",
        "relate": version("relate-db"),
        "db": str(app.state.settings.db_path),
        "person": _person(),
        "nodes": nodes["n"],
        "relationships": rels["n"],
    }


@app.get("/api/minmax")
async def minmax() -> dict:
    row = _store().execute_one(
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        RETURN min(d.date) AS minDate, max(d.date) AS maxDate,
               min(d.dayIndex) AS minIndex, max(d.dayIndex) AS maxIndex
        """,
        {"pid": _person()},
    )
    return row or {}


@app.get("/api/today")
async def today(date: str | None = None) -> dict:
    value = analytics.daily_context(_store()._conn, _person(), date)
    if not value:
        raise HTTPException(status_code=404, detail="No day found")
    return value


@app.get("/api/journal")
async def journal(limit: int = 60) -> dict:
    return analytics.journal(_store()._conn, _person(), limit=limit)


@app.get("/api/patterns")
async def patterns(windowDays: int = 90) -> dict:
    return analytics.association(_store()._conn, _person(), window_days=windowDays)


@app.get("/api/insights")
async def insights() -> list[dict]:
    rows = _store().execute(
        """
        MATCH (p:Person {id: $pid})-[:HAS_INSIGHT]->(i:Insight)
        OPTIONAL MATCH (i)-[:SUPPORTED_BY]->(w:EvidenceWindow)
        RETURN i.id AS id, i.type AS type, i.claimType AS claimType,
               i.summary AS summary, i.status AS status, i.createdAt AS createdAt,
               w.id AS windowId, w.startDate AS startDate, w.endDate AS endDate,
               w.sampleSize AS sampleSize, w.phase AS phase
        ORDER BY i.createdAt DESC
        """,
        {"pid": _person()},
    )
    grouped: dict[str, dict] = {}
    for row in rows:
        item = grouped.setdefault(
            row["id"],
            {
                "id": row["id"],
                "type": row["type"],
                "claimType": row["claimType"],
                "summary": row["summary"],
                "status": row["status"],
                "createdAt": row["createdAt"],
                "windows": [],
            },
        )
        if row["windowId"]:
            item["windows"].append(
                {
                    "id": row["windowId"],
                    "startDate": row["startDate"],
                    "endDate": row["endDate"],
                    "sampleSize": row["sampleSize"],
                    "phase": row["phase"],
                }
            )
    return list(grouped.values())


@app.get("/api/insights/{insight_id}/evidence")
async def evidence(insight_id: str) -> dict:
    value = analytics.evidence_path(_store()._conn, insight_id)
    if not value:
        raise HTTPException(status_code=404, detail="Insight not found")
    return value


@app.get("/api/experiments")
async def list_experiments() -> list[dict]:
    return analytics.experiments_summary(_store()._conn, _person())


@app.get("/api/experiments/{experiment_id}")
async def get_experiment(experiment_id: str) -> dict:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return value


@app.post("/api/experiments")
async def create_experiment(design: ExperimentDesign) -> dict:
    try:
        return experiments.create_experiment(
            _store()._conn, _person(), design.model_dump()
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/experiments/{experiment_id}/checkins")
async def create_checkin(experiment_id: str, body: CheckInIn) -> dict:
    try:
        return experiments.add_checkin(
            _store()._conn,
            experiment_id,
            body.date,
            body.status,
            body.adherence,
            body.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/experiments/{experiment_id}/evaluate")
async def evaluate(experiment_id: str) -> dict:
    try:
        return analytics.evaluate_experiment(
            _store()._conn, experiment_id, persist=True
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/next")
async def next_experiments() -> list[dict]:
    return analytics.what_to_test_next(_store()._conn, _person())


@app.get("/api/next/plan")
async def next_plan() -> dict:
    return analytics.experiment_plan(_store()._conn, _person())


@app.get("/api/ask/suggestions")
async def ask_suggestions() -> list[dict]:
    return ask.suggestions(_store()._conn, _person())


@app.post("/api/ask")
async def ask_graph(body: AskIn) -> dict:
    return ask.answer(
        _store()._conn,
        _person(),
        body.question,
        body.intent,
        settings=app.state.settings,
    )


class InvestigateIn(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    model: bool = False


@app.get("/api/agent/tools")
async def agent_tools() -> list[dict]:
    """The versioned tool contracts the agent is allowed to use."""
    return tools.catalog()


@app.post("/api/agent/investigate")
async def agent_investigate(body: InvestigateIn) -> dict:
    """Run one bounded investigation. Read-only apart from its own summary record.

    This stays ``async`` on purpose: Relate connections are thread-affine, and a
    sync endpoint would run in the threadpool and lose the connection.
    """
    provider = None
    if body.model:
        from .providers.opencode import OpenCodeProvider

        provider = OpenCodeProvider(app.state.settings)
    return agents.investigate(_store(), _person(), body.question, provider=provider)


class ProposeIn(BaseModel):
    hypothesis: str = Field(min_length=5, max_length=400)
    behaviour: str = ""
    baseline_days: int = Field(default=14, ge=7, le=60)
    intervention_days: int = Field(default=21, ge=7, le=90)


class RejectIn(BaseModel):
    reason: str = ""


@app.get("/api/agent/proposals")
async def list_proposals() -> list[dict]:
    return approvals.list_pending(_store()._conn, _person())


@app.post("/api/agent/proposals")
async def create_proposal(body: ProposeIn) -> dict:
    design = {
        "name": body.hypothesis[:80],
        "hypothesis": body.hypothesis,
        "behaviour": body.behaviour,
        "baselineDays": body.baseline_days,
        "interventionDays": body.intervention_days,
        "primaryOutcome": "sleep_onset_min",
        "secondaryOutcome": "energy",
        "confounders": [],
    }
    return approvals.create(_store()._conn, _person(), design)


@app.get("/api/agent/proposals/{proposal_id}")
async def get_proposal(proposal_id: str) -> dict:
    value = approvals.get(_store()._conn, proposal_id)
    if not value:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return value


@app.post("/api/agent/proposals/{proposal_id}/approve")
async def approve_proposal(proposal_id: str) -> dict:
    try:
        return approvals.approve(_store()._conn, _person(), proposal_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/agent/proposals/{proposal_id}/reject")
async def reject_proposal(proposal_id: str, body: RejectIn | None = None) -> dict:
    try:
        return approvals.reject(
            _store()._conn, proposal_id, (body.reason if body else "") or ""
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/search")
async def search(q: str, limit: int = 10) -> list[dict]:
    return analytics.search_habits(_store()._conn, q, limit=limit)


@app.get("/api/semantic")
async def semantic(q: str, limit: int = 8) -> list[dict]:
    return analytics.semantic_search(_store()._conn, q, limit=limit)


@app.post("/api/import")
async def import_data(body: ImportIn) -> dict:
    try:
        person_id = body.person or _person()
        days = [day.model_dump() for day in body.days]
        if not days and body.csv:
            days = importing.parse_csv(body.csv)
        if not days:
            raise ValueError("Supply days as JSON or CSV.")
        return importing.import_days(
            _store()._conn,
            person_id,
            days,
            display_name=body.displayName or "You",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/graph")
async def graph() -> dict:
    return analytics.graph_payload(_store()._conn)


@app.get("/api/schema")
async def schema() -> list[dict]:
    rows = _store().execute(
        "MATCH (n) RETURN labels(n) AS labels, count(*) AS count ORDER BY count DESC"
    )
    return [
        {"label": (row["labels"] or ["Node"])[0], "count": row["count"]}
        for row in rows
    ]


@app.get("/api/relate/queries")
async def relate_query_list() -> list[dict]:
    return relate_queries.list_queries()


@app.get("/api/relate/query/{query_id}")
async def relate_query_run(query_id: str) -> dict:
    try:
        return relate_queries.run_query(_store()._conn, query_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown query") from exc


@app.get("/api/relate/path")
async def relate_path(from_id: str, to_id: str) -> dict:
    return analytics.shortest_path(_store()._conn, from_id, to_id)


@app.get("/api/ai/status")
async def ai_status() -> dict:
    return await asyncio.to_thread(ai.status, app.state.settings)


@app.post("/api/relate/nl")
async def relate_nl(body: CypherQuestionIn) -> dict:
    # The network call runs in a worker; the Relate fallback stays on this
    # thread because Relate connections are thread-affine.
    model = await asyncio.to_thread(ai.model_cypher, body.question, app.state.settings)
    if model.get("ok"):
        return model
    return ai.curated_for(_store()._conn, _person(), body.question, model.get("error", ""))


@app.post("/api/relate/run")
async def relate_run(body: CypherRunIn) -> dict:
    try:
        return ai.run(_store()._conn, body.cypher, body.limit, body.params)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/export/experiment/{experiment_id}.md", response_class=PlainTextResponse)
async def export_experiment_markdown(experiment_id: str) -> str:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment_markdown(value, _store_label())


@app.get("/api/export/experiment/{experiment_id}.pdf")
async def export_experiment_pdf(experiment_id: str, download: bool = False) -> Response:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    payload = pdf.build_experiment_report(
        value,
        store_label=_store_label(),
        relate_version=_relate_version(),
        generated_at=date.today().isoformat(),
    )
    filename = _safe_filename(value.get("name") or experiment_id) + "-report.pdf"
    disposition = "attachment" if download else "inline"
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )


@app.get("/api/export/experiment/{experiment_id}.json")
async def export_experiment_json(experiment_id: str) -> dict:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return value


@app.get("/api/export/experiment/{experiment_id}.csv", response_class=PlainTextResponse)
async def export_experiment_csv(experiment_id: str) -> str:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    result = value.get("result") or {}
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["field", "value"])
    writer.writerow(["name", value.get("name")])
    writer.writerow(["status", value.get("status")])
    writer.writerow(["behaviour", value.get("behaviour") or ""])
    writer.writerow(["start_date", value.get("startDate")])
    writer.writerow(["end_date", value.get("endDate")])
    for phase, stats in (value.get("phasesDetail") or {}).items():
        writer.writerow([f"{phase}_n", stats.get("n")])
        writer.writerow([f"{phase}_mean_onset_min", stats.get("meanOnset")])
        writer.writerow([f"{phase}_mean_energy", stats.get("meanEnergy")])
        writer.writerow([f"{phase}_missing_days", stats.get("missingDays")])
        adherence = stats.get("adherence") or {}
        for key, count in adherence.items():
            writer.writerow([f"{phase}_checkins_{key}", count])
    for key in ("deltaOnsetMin", "ciLow", "ciHigh", "deltaEnergy", "ciEnergyLow", "ciEnergyHigh", "adherenceRate"):
        writer.writerow([key, result.get(key)])
    writer.writerow(["confounders", ", ".join(result.get("confounders") or [])])
    writer.writerow(["summary", result.get("summary") or ""])
    return out.getvalue()


@app.get("/api/export/experiment/{experiment_id}")
async def export_experiment(experiment_id: str) -> dict:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return value


@app.get("/api/run/graph")
async def run_graph() -> dict:
    """The live store as JSON for the in-browser Relate WASM page.

    The browser cannot open a .rl file, so it rebuilds the graph from this
    payload. Cached until the store file changes, so the page shows the store
    as it is now rather than a snapshot committed months ago.
    """
    store = _store()
    try:
        stamp = store.path.stat().st_mtime_ns
    except OSError:
        stamp = 0
    cached = getattr(app.state, "run_graph_cache", None)
    if cached and cached[0] == stamp:
        return cached[1]
    label = store.path.name
    try:
        label = store.path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        pass
    payload = graph_export.export_payload(store.execute, f"{label} (live)")
    app.state.run_graph_cache = (stamp, payload)
    return payload


@app.get("/", include_in_schema=False)
async def index() -> HTMLResponse:
    """Serve the shell with fingerprinted asset URLs."""
    version = _asset_version()
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    for asset in ("/app.js", "/styles.css", "/graph.js", "/graph3d.js"):
        html = html.replace(f'"{asset}"', f'"{asset}?v={version}"')
    return HTMLResponse(html, headers={"Cache-Control": "no-cache, must-revalidate"})


app.mount("/run", StaticFiles(directory=TRY_DIR, html=True), name="run")
app.mount("/demo", StaticFiles(directory=DEMO_DIR, html=True), name="demo")
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
