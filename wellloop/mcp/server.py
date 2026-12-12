"""Optional WellLoop MCP server.

Run it as a separate process when the web server is not holding the store:

    .venv/bin/python -m wellloop.mcp.server

The tools are read-only. Relate's own `relate serve --mcp --read-only` exposes
raw read Cypher; these tools expose the product's questions instead.
"""

from __future__ import annotations

import json
import os
from typing import Any

from mcp.server.mcpserver import MCPServer

from .. import analytics, approvals
from ..config import get_settings
from ..store import Store

server = MCPServer(
    "WellLoop",
    instructions=(
        "Use these tools to answer questions about one person's wellness graph. "
        "Every number is an association or a deterministic comparison, not medical advice."
    ),
)

_store: Store | None = None


def _get_store() -> Store:
    global _store
    if _store is None:
        _store = Store(get_settings().db_path)
    return _store


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, default=str)


@server.tool(description="Today's sleep, habits, energy, check-ins and data gaps")
async def get_daily_context(date: str | None = None) -> str:
    return _json(analytics.daily_context(_get_store()._conn, get_settings().person_id, date))


@server.tool(description="The caffeine/sleep/energy association with its evidence window and sample size")
async def get_pattern(window_days: int = 60) -> str:
    return _json(analytics.association(_get_store()._conn, get_settings().person_id, window_days))


@server.tool(description="The exact graph path from an insight to its supporting days and observations")
async def explain_insight(insight_id: str = "insight-caffeine-sleep-energy") -> str:
    value = analytics.evidence_path(_get_store()._conn, insight_id)
    return _json(value or {"error": "insight not found"})


@server.tool(description="List experiments with their phases and stored result")
async def list_experiments() -> str:
    return _json(analytics.experiments_summary(_get_store()._conn, get_settings().person_id))


@server.tool(description="One experiment: plan, phases, adherence and result")
async def get_experiment(experiment_id: str) -> str:
    value = analytics.experiment_detail(_get_store()._conn, experiment_id)
    return _json(value or {"error": "experiment not found"})


@server.tool(description="Untested hypotheses ranked by relevance and feasibility")
async def what_to_test_next() -> str:
    return _json(analytics.what_to_test_next(_get_store()._conn, get_settings().person_id))


@server.tool(
    description=(
        "Draft an experiment proposal for a hypothesis. The proposal is stored as "
        "pending; nothing is created until a person approves it in the app."
    )
)
async def propose_experiment(hypothesis: str, behaviour: str = "") -> str:
    settings = get_settings()
    design = {
        "name": hypothesis[:80],
        "hypothesis": hypothesis,
        "behaviour": behaviour,
        "baselineDays": 14,
        "interventionDays": 21,
        "primaryOutcome": "sleep_onset_min",
        "secondaryOutcome": "energy",
        "confounders": [],
    }
    return _json(approvals.create(_get_store()._conn, settings.person_id, design))


@server.tool(
    description=(
        "Approve a pending proposal and create its experiment. Refused unless the "
        "operator sets WELLLOOP_MCP_WRITES=1 for this process."
    )
)
async def approve_proposal(proposal_id: str) -> str:
    if os.environ.get("WELLLOOP_MCP_WRITES") != "1":
        return _json(
            {
                "error": "writes are disabled for MCP; set WELLLOOP_MCP_WRITES=1 to allow approvals",
                "proposalId": proposal_id,
            }
        )
    settings = get_settings()
    try:
        return _json(approvals.approve(_get_store()._conn, settings.person_id, proposal_id))
    except ValueError as error:
        return _json({"error": str(error), "proposalId": proposal_id})


if __name__ == "__main__":
    server.run("stdio")
