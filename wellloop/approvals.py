"""Experiment proposals and the human approval gate.

The agent may draft a proposal; only an explicit approval creates an experiment.
Every decision writes an ``AuditEvent`` so the trail is inspectable.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any

from . import experiments


def _rows(conn: Any, cypher: str, params: dict | None = None) -> list[dict]:
    result = conn.execute(cypher, params or {})
    if isinstance(result, list):
        return result
    fetched = result.fetchall() if hasattr(result, "fetchall") else list(result)
    return [dict(row) for row in fetched]


def audit(conn: Any, kind: str, subject: str, actor: str = "person", detail: str = "") -> None:
    _rows(
        conn,
        """
        MERGE (a:AuditEvent {id: $id})
        SET a.kind = $kind, a.subject = $subject, a.actor = $actor,
            a.detail = $detail, a.at = $at
        """,
        {
            "id": f"{kind}:{subject}:{uuid.uuid4().hex[:8]}",
            "kind": kind,
            "subject": subject,
            "actor": actor,
            "detail": detail[:400],
            "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        },
    )


def create(conn: Any, person_id: str, design: dict) -> dict:
    proposal_id = f"prop-{uuid.uuid4().hex[:10]}"
    if not design.get("startDate"):
        rows = _rows(
            conn,
            "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN min(d.date) AS first",
            {"pid": person_id},
        )
        if rows and rows[0].get("first"):
            design = {**design, "startDate": rows[0]["first"]}
    _rows(
        conn,
        """
        MERGE (pr:ExperimentProposal {id: $id})
        SET pr.name = $name, pr.hypothesis = $hypothesis, pr.behaviour = $behaviour,
            pr.status = 'pending', pr.design = $design, pr.createdAt = $at
        WITH pr
        MATCH (p:Person {id: $pid})
        MERGE (p)-[:PROPOSED]->(pr)
        """,
        {
            "id": proposal_id,
            "pid": person_id,
            "name": design.get("name") or "",
            "hypothesis": design.get("hypothesis") or "",
            "behaviour": design.get("behaviour") or "",
            "design": json.dumps(design, ensure_ascii=False, separators=(",", ":")),
            "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        },
    )
    audit(conn, "proposal.created", proposal_id, detail=design.get("hypothesis") or "")
    return get(conn, proposal_id) or {"id": proposal_id, "status": "pending"}


def get(conn: Any, proposal_id: str) -> dict | None:
    rows = _rows(
        conn,
        """
        MATCH (pr:ExperimentProposal {id: $id})
        RETURN pr.id AS id, pr.name AS name, pr.hypothesis AS hypothesis,
               pr.behaviour AS behaviour, pr.status AS status,
               pr.design AS design, pr.createdAt AS createdAt,
               pr.decidedAt AS decidedAt, pr.experimentId AS experimentId
        """,
        {"id": proposal_id},
    )
    if not rows:
        return None
    proposal = rows[0]
    try:
        proposal["design"] = json.loads(proposal.get("design") or "{}")
    except json.JSONDecodeError:
        proposal["design"] = {}
    return proposal


def approve(conn: Any, person_id: str, proposal_id: str) -> dict:
    proposal = get(conn, proposal_id)
    if proposal is None:
        raise ValueError("unknown proposal")
    if proposal.get("status") == "approved" and proposal.get("experimentId"):
        return {"status": "approved", "experimentId": proposal["experimentId"], "reused": True}

    design = proposal.get("design") or {}
    experiment = experiments.create_experiment(conn, person_id, design)
    _rows(
        conn,
        """
        MATCH (pr:ExperimentProposal {id: $id})
        SET pr.status = 'approved', pr.decidedAt = $at, pr.experimentId = $eid
        """,
        {"id": proposal_id, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "eid": experiment.get("id")},
    )
    audit(conn, "proposal.approved", proposal_id, detail=str(experiment.get("id") or ""))
    return {"status": "approved", "experimentId": experiment.get("id"), "experiment": experiment}


def reject(conn: Any, proposal_id: str, reason: str = "") -> dict:
    proposal = get(conn, proposal_id)
    if proposal is None:
        raise ValueError("unknown proposal")
    if proposal.get("status") == "rejected":
        return {"status": "rejected", "reused": True}
    _rows(
        conn,
        """
        MATCH (pr:ExperimentProposal {id: $id})
        SET pr.status = 'rejected', pr.decidedAt = $at, pr.reason = $reason
        """,
        {"id": proposal_id, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "reason": reason[:200]},
    )
    audit(conn, "proposal.rejected", proposal_id, detail=reason)
    return {"status": "rejected"}


def list_pending(conn: Any, person_id: str) -> list[dict]:
    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:PROPOSED]->(pr:ExperimentProposal)
        WHERE pr.status = 'pending'
        RETURN pr.id AS id, pr.name AS name, pr.hypothesis AS hypothesis,
               pr.createdAt AS createdAt
        ORDER BY pr.createdAt DESC
        """,
        {"pid": person_id},
    )
    return rows
