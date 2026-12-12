"""Optional OpenCode layer + a guarded read-only Cypher runner.

The console can accept a plain-English question, ask an OpenCode model for one
read-only Cypher query, validate it, and run it against the same Relate store.
No model is required: every endpoint degrades to the curated queries in
``wellloop/ask.py`` and the app keeps working.

Two OpenCode transports are supported, matching the `charter` project:
  * local server:  OPENCODE_BASE_URL=http://127.0.0.1:4096  (`opencode serve`)
  * Console API:   OPENCODE_BASE_URL=https://opencode.ai/inference/openai/v1
                   with `opencodeapi=...`
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from typing import Any
from urllib import error as urlerror
from urllib import request as urlrequest

import relate

from . import ask

TIMEOUT_DEFAULT = 120
MAX_ROWS = 200

SCHEMA = """
Node labels:
  Person(id, displayName)
  Day(id, date, dayIndex, weekday, phase)
  SleepSession(id, onsetMin, onsetTime, durationMin, quality)
      onsetMin = minutes after 22:00; sleep belongs to the wake-up Day.
  MoodEntry(id, energy, mood, stress)
  HabitEvent(id, type, label, time, notes, value)
      types include afternoon_caffeine, morning_caffeine, evening_walk, late_screen
  ActivitySession(id, type, intensity, durationMin, late)
  CheckIn(id, status, adherence, notes)   status: done | skipped | unknown
  Confounder(id, name, label)
  CoverageWindow(id, date, metric, state)
  Experiment(id, name, status, behaviour, startDate, endDate, primaryOutcome, secondaryOutcome)
  ExperimentPhase(id, type, startDate, endDate)   type: baseline | intervention
  AnalysisPlan(id, targetBehaviour, primaryOutcome, secondaryOutcome, minN, lockedAt)
  ExperimentResult(id, status, summary, deltaOnsetMin, deltaEnergy, ciLow, ciHigh, adherenceRate)
  EvidenceWindow(id, kind, startDate, endDate, sampleSize, phase)
  Insight(id, claimType, summary, status)
  Hypothesis(id, statement, status)

Relationships (direction matters):
  (Person)-[:HAS_DAY]->(Day)
  (Day)-[:NEXT_DAY]->(Day)
  (Day)-[:HAS_SLEEP]->(SleepSession)
  (Day)-[:HAS_MOOD]->(MoodEntry)
  (Day)-[:HAS_HABIT]->(HabitEvent)
  (Day)-[:HAS_ACTIVITY]->(ActivitySession)
  (CheckIn)-[:FOR_DAY]->(Day)
  (CheckIn)-[:FOR_EXPERIMENT]->(Experiment)
  (Experiment)-[:HAS_PHASE]->(ExperimentPhase)
  (ExperimentPhase)-[:INCLUDES_DAY]->(Day)
  (Confounder)-[:OCCURS_ON]->(Day)
  (Confounder)-[:AFFECTS]->(ExperimentPhase)
  (Experiment)-[:HAS_RESULT]->(ExperimentResult)
  (ExperimentResult)-[:DERIVED_FROM]->(EvidenceWindow)
  (EvidenceWindow)-[:CONTAINS]->(Day)
  (Person)-[:HAS_INSIGHT]->(Insight)
  (Person)-[:HAS_HYPOTHESIS]->(Hypothesis)
  (Person)-[:HAS_EXPERIMENT]->(Experiment)
  (Insight)-[:SUPPORTED_BY]->(EvidenceWindow)
  (Insight)-[:GENERATED_FROM]->(Hypothesis)
  (Experiment)-[:TESTS]->(Hypothesis)

Temporal rule:
  A habit on Day D affects the night that belongs to D's next day:
  (D)-[:NEXT_DAY]->(D2)-[:HAS_SLEEP]->(s)
  Do not compare a habit with the sleep already attached to D.
""".strip()

EXAMPLES = """
Question: which days had afternoon caffeine and what was the next night's sleep onset?
Cypher:
MATCH (d:Day)-[:HAS_HABIT]->(h:HabitEvent {type:'afternoon_caffeine'})
OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN d.date AS date, h.label AS habit, s.onsetTime AS next_onset, s.onsetMin AS onset_min
ORDER BY d.date DESC LIMIT 30

Question: compare mean sleep onset between the experiment phases
Cypher:
MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_PHASE]->(p:ExperimentPhase)
OPTIONAL MATCH (p)-[:INCLUDES_DAY]->(d:Day)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN p.type AS phase, count(DISTINCT d) AS days, avg(s.onsetMin) AS mean_onset
ORDER BY phase LIMIT 10

Question: which confounders affect the intervention phase?
Cypher:
MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_PHASE]->(p:ExperimentPhase {type:'intervention'})<-[:AFFECTS]-(c:Confounder)
RETURN p.type AS phase, c.label AS confounder LIMIT 50

Question: which hypotheses have never been tested?
Cypher:
MATCH (p:Person {id:'demo-person'})-[:HAS_HYPOTHESIS]->(h:Hypothesis)
WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
RETURN h.id AS id, h.statement AS statement, h.status AS status LIMIT 20
""".strip()

SYSTEM = """You write exactly one read-only Cypher query for Neo4j Relate (a Cypher subset).
Return ONLY the query text. No markdown fences, no explanation, no prose.
Use only the labels, properties and relationships in the schema. Never write:
no CREATE, MERGE, SET, DELETE, REMOVE, DROP, ALTER, LOAD or FOREACH.
Add LIMIT 50 or fewer. Prefer explicit relationship directions.
If the question cannot be answered from the schema, return:
RETURN 'not answerable from this graph' AS message LIMIT 1
"""

WRITE_RE = re.compile(
    r"\b(CREATE|MERGE|SET|DELETE|DETACH|REMOVE|DROP|ALTER|LOAD\s+CSV|FOREACH|COPY|APOC)\b",
    re.IGNORECASE,
)


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def config(settings: Any = None) -> dict[str, Any]:
    base = _env("OPENCODE_BASE_URL") or _env("OPENCODE_BASE_URL_OLD") or "http://127.0.0.1:4096"
    base = base.rstrip("/")
    key = _env("opencodeapi") or _env("OPENCODE_API_KEY") or _env("OPENCODEAPIKEY")
    provider = _env("OPENCODE_PROVIDER", "opencode-go")
    model = _env("OPENCODE_MODEL", "deepseek-v4.1-flash")
    try:
        timeout = max(10, int(_env("OPENCODE_TIMEOUT", str(TIMEOUT_DEFAULT))))
    except ValueError:
        timeout = TIMEOUT_DEFAULT
    is_console = "opencode.ai" in base and (
        base.endswith("/v1") or "inference/openai" in base
    )
    return {
        "base": base,
        "key": key,
        "provider": provider,
        "model": model,
        "timeout": timeout,
        "mode": "console" if is_console else "server",
    }


def _headers(cfg: dict[str, Any]) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "wellloop-demo/1.0",
    }
    if cfg["mode"] == "console":
        headers["Authorization"] = f"Bearer {cfg['key']}"
        headers["x-opencode-session"] = f"wellloop-{uuid.uuid4()}"
    else:
        password = _env("OPENCODE_SERVER_PASSWORD")
        if password:
            headers["Authorization"] = f"Bearer {password}"
    return headers


def _json_request(
    url: str, body: dict | None, cfg: dict[str, Any], method: str = "POST", timeout: int | None = None
) -> Any:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urlrequest.Request(url, data=data, headers=_headers(cfg), method=method)
    with urlrequest.urlopen(request, timeout=timeout or cfg["timeout"]) as response:
        raw = response.read()
    return json.loads(raw) if raw else {}


def _console_chat(prompt: str, cfg: dict[str, Any], system: str = SYSTEM) -> str:
    if not cfg["key"]:
        raise RuntimeError("no OpenCode API key configured")
    payload = {
        "model": cfg["model"],
        "temperature": 0,
        "max_tokens": 700,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    data = _json_request(f"{cfg['base']}/chat/completions", payload, cfg)
    return ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "") or ""


def _message_text(message: dict) -> str:
    parts = message.get("parts") or []
    return "".join(
        str(part.get("text") or "")
        for part in parts
        if isinstance(part, dict) and part.get("type") == "text"
    ).strip()


def _server_chat(prompt: str, cfg: dict[str, Any], system: str = SYSTEM) -> str:
    base = cfg["base"]
    session = _json_request(f"{base}/session", {"title": "wellloop console"}, cfg, timeout=15)
    session_id = session.get("id")
    if not session_id:
        raise RuntimeError("OpenCode server did not return a session id")
    body = {
        "model": {"providerID": cfg["provider"], "modelID": cfg["model"]},
        "tools": {},
        "system": system,
        "parts": [{"type": "text", "text": prompt}],
    }
    try:
        try:
            result = _json_request(f"{base}/session/{session_id}/message", body, cfg)
            text = _message_text(result) if isinstance(result, dict) else ""
            if text:
                return text
        except (TimeoutError, urlerror.URLError):
            # The server can keep working after the socket times out; poll below.
            pass
        deadline = time.time() + min(cfg["timeout"], 45)
        last_error = ""
        while time.time() < deadline:
            messages = _json_request(
                f"{base}/session/{session_id}/message", None, cfg, method="GET", timeout=15
            )
            if not isinstance(messages, list):
                messages = []
            assistant = [
                item for item in messages
                if isinstance(item, dict) and (item.get("info") or {}).get("role") == "assistant"
            ]
            if assistant:
                info = assistant[-1].get("info") or {}
                error = info.get("error")
                if error:
                    detail = (error.get("data") or {}).get("message") or error.get("name") or "model error"
                    last_error = str(detail)
                    break
                text = _message_text(assistant[-1])
                if text and (info.get("time") or {}).get("completed"):
                    return text
            time.sleep(0.8)
        if last_error:
            raise RuntimeError(last_error)
        raise RuntimeError("OpenCode server did not return an answer in time")
    finally:
        try:
            _json_request(f"{base}/session/{session_id}", None, cfg, method="DELETE", timeout=5)
        except Exception:
            pass


def _ask_model(prompt: str, cfg: dict[str, Any], system: str = SYSTEM) -> str:
    if cfg["mode"] == "console":
        return _console_chat(prompt, cfg, system=system)
    return _server_chat(prompt, cfg, system=system)


def complete(system: str, prompt: str, settings: Any = None) -> dict[str, Any]:
    """Run one plain-language completion through the configured OpenCode model.

    Unlike ``model_cypher`` this does not validate the output as Cypher. It is the
    prose layer for Ask the Graph.
    """
    cfg = config(settings)
    started = time.perf_counter()
    try:
        text = _ask_model(prompt, cfg, system=system)
        used = bool(text.strip())
        return {
            "used": used,
            "provider": cfg["provider"],
            "model": cfg["model"],
            "mode": cfg["mode"],
            "text": text.strip(),
            "ms": round((time.perf_counter() - started) * 1000, 2),
            **({"reason": "empty response"} if not used else {}),
        }
    except Exception as exc:  # noqa: BLE001 - the deterministic answer stays
        return {
            "used": False,
            "provider": cfg["provider"],
            "model": cfg["model"],
            "mode": cfg["mode"],
            "reason": f"{type(exc).__name__}: {exc}"[:240],
            "ms": round((time.perf_counter() - started) * 1000, 2),
        }


def status(settings: Any = None, probe: bool = True) -> dict[str, Any]:
    cfg = config(settings)
    payload: dict[str, Any] = {
        "mode": cfg["mode"],
        "provider": cfg["provider"],
        "model": cfg["model"],
        "base": cfg["base"],
        "configured": bool(cfg["key"]) if cfg["mode"] == "console" else True,
        "available": None,
        "reason": "",
    }
    if not probe:
        return payload
    if cfg["mode"] == "console" and not cfg["key"]:
        payload["available"] = False
        payload["reason"] = "no OpenCode API key configured"
        return payload
    try:
        if cfg["mode"] == "server":
            _json_request(f"{cfg['base']}/config", None, cfg, method="GET", timeout=3)
        payload["available"] = True
    except Exception as error:  # noqa: BLE001 - status must never raise
        payload["available"] = False
        payload["reason"] = f"{type(error).__name__}: {error}"[:240]
    return payload


def clean_cypher(text: str) -> str:
    raw = (text or "").strip()
    raw = re.sub(r"^```(?:cypher|sql)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    raw = raw.strip().strip("`").strip()
    if raw.lower().startswith("cypher:"):
        raw = raw[7:].strip()
    return raw


def validate_read_only(cypher: str) -> str:
    text = clean_cypher(cypher)
    if not text:
        raise ValueError("The query is empty.")
    body = text.rstrip(";").strip()
    if ";" in body:
        raise ValueError("Only one statement is allowed.")
    if not re.match(r"^(MATCH|CALL|WITH|RETURN)\b", body, re.IGNORECASE):
        raise ValueError("The query must start with MATCH, CALL, WITH or RETURN.")
    if WRITE_RE.search(body):
        raise ValueError("Only read-only Cypher is allowed.")
    if not re.search(r"\bLIMIT\s+\d+", body, re.IGNORECASE):
        body = f"{body}\nLIMIT 50"
    return body


def model_cypher(question: str, settings: Any = None) -> dict[str, Any]:
    """Ask the model for one read-only query. Never touches the Relate store,
    so this is safe to run in a worker thread."""
    question = (question or "").strip()
    cfg = config(settings)
    started = time.perf_counter()
    try:
        text = _ask_model(
            f"Schema:\n{SCHEMA}\n\nExamples:\n{EXAMPLES}\n\nQuestion: {question}\nCypher:",
            cfg,
        )
        return {
            "ok": True,
            "source": "model",
            "cypher": validate_read_only(text),
            "provider": cfg["provider"],
            "model": cfg["model"],
            "mode": cfg["mode"],
            "ms": round((time.perf_counter() - started) * 1000, 2),
        }
    except Exception as exc:  # noqa: BLE001 - fallback is the contract
        return {
            "ok": False,
            "source": "none",
            "error": f"{type(exc).__name__}: {exc}"[:240],
            "provider": cfg["provider"],
            "model": cfg["model"],
            "mode": cfg["mode"],
            "ms": round((time.perf_counter() - started) * 1000, 2),
        }


def curated_for(
    conn: relate.Connection,
    person_id: str,
    question: str,
    error: str = "",
) -> dict[str, Any]:
    """Deterministic fallback that still runs real Cypher against the store."""
    started = time.perf_counter()
    try:
        result = ask.answer(conn, person_id, question)
        queries = result.get("queries") or []
        if queries:
            note = f"Model unavailable ({error}). " if error else ""
            return {
                "ok": True,
                "source": "curated",
                "cypher": validate_read_only(queries[0]["cypher"]),
                "params": queries[0].get("params") or {},
                "provider": "wellloop",
                "model": "curated intents",
                "mode": "deterministic",
                "note": f"{note}Using a curated {result.get('intentLabel', 'query')} query.",
                "ms": round((time.perf_counter() - started) * 1000, 2),
            }
    except Exception as exc:  # noqa: BLE001
        error = f"{error}; fallback: {type(exc).__name__}: {exc}"[:240]
    return {
        "ok": False,
        "source": "none",
        "error": error or "No model and no curated fallback matched.",
        "ms": round((time.perf_counter() - started) * 1000, 2),
    }


def generate_for(
    conn: relate.Connection, person_id: str, question: str, settings: Any = None
) -> dict[str, Any]:
    """Convenience wrapper for direct callers and tests."""
    result = model_cypher(question, settings)
    if result.get("ok"):
        return result
    return curated_for(conn, person_id, question, result.get("error", ""))


def run(
    conn: relate.Connection,
    cypher: str,
    limit: int = MAX_ROWS,
    params: dict | None = None,
) -> dict[str, Any]:
    text = validate_read_only(cypher)
    capped = min(max(1, limit), MAX_ROWS)
    started = time.perf_counter()
    rows = [dict(row) for row in conn.execute(text, params or {}).fetchall()]
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    return {
        "cypher": text,
        "columns": list(rows[0].keys()) if rows else [],
        "rows": rows[:capped],
        "count": len(rows),
        "returned": min(len(rows), capped),
        "ms": elapsed,
        "readOnly": True,
    }
