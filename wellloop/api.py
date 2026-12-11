from __future__ import annotations

import csv
import io
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import analytics, experiments, importing, relate_queries
from .config import get_settings
from .seed import build_demo
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
TRY_DIR = ROOT / "docs" / "try"
DEMO_DIR = ROOT / "docs" / "demo"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if not settings.db_path.exists():
        build_demo(settings.db_path, person_id=settings.person_id)
    app.state.settings = settings
    app.state.store = Store(settings.db_path)
    yield
    app.state.store.close()


app = FastAPI(
    title="WellLoop",
    description="Personal wellness experiment OS on an embedded Relate graph",
    version="0.1.0",
    lifespan=lifespan,
)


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
    days: list[ImportDayIn]


def _store() -> Store:
    return app.state.store


def _person() -> str:
    return app.state.settings.person_id


@app.get("/api/health")
async def health() -> dict:
    store = _store()
    nodes = store.execute_one("MATCH (n) RETURN count(*) AS n") or {"n": 0}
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
        return importing.import_days(
            _store()._conn,
            person_id,
            [day.model_dump() for day in body.days],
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


@app.get("/api/export/experiment/{experiment_id}.md", response_class=PlainTextResponse)
async def export_experiment_markdown(experiment_id: str) -> str:
    value = analytics.experiment_detail(_store()._conn, experiment_id)
    if not value:
        raise HTTPException(status_code=404, detail="Experiment not found")
    result = value.get("result") or {}
    lines = [
        f"# {value['name']}",
        "",
        f"**Status:** {value['status']}",
        f"**Behaviour:** {value.get('behaviour') or ''}",
        f"**Window:** {value.get('startDate')} to {value.get('endDate')}",
        "",
        "## Result",
        "",
        result.get("summary") or "Not evaluated yet.",
        "",
        "## Evidence",
        "",
    ]
    for phase, stats in (value.get("phasesDetail") or {}).items():
        lines.append(
            f"- **{phase}:** {stats['n']} complete nights, mean onset "
            f"{stats['meanOnset'] if stats['meanOnset'] is not None else 'n/a'} min, "
            f"adherence {stats['adherence']}."
        )
    lines.append("")
    lines.append("_Synthetic data. Wellness self-observation, not medical advice._")
    return "\n".join(lines)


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


app.mount("/try", StaticFiles(directory=TRY_DIR, html=True), name="try")
app.mount("/demo", StaticFiles(directory=DEMO_DIR, html=True), name="demo")
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
