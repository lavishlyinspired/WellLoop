from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wellloop import analytics  # noqa: E402
from wellloop.config import get_settings  # noqa: E402
from wellloop.store import Store  # noqa: E402


def main() -> None:
    settings = get_settings()
    with Store(settings.db_path) as store:
        conn = store._conn
        try:
            display_path = settings.db_path.relative_to(ROOT)
        except ValueError:
            display_path = settings.db_path
        labels = store.execute(
            "MATCH (n) RETURN labels(n) AS labels, count(*) AS n ORDER BY n DESC"
        )
        rels = store.execute(
            "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY n DESC"
        )
        pattern = analytics.association(conn, settings.person_id)
        result = analytics.evaluate_experiment(conn, "exp-caffeine-2pm", persist=False)
        evidence = analytics.evidence_path(conn, "insight-caffeine-sleep-energy")
        next_items = analytics.what_to_test_next(conn, settings.person_id)

    lines = [
        "# WellLoop graph report",
        "",
        "_Generated from `examples/demo.rl` by `scripts/graph_report.py`. Synthetic data._",
        "",
        "## Store",
        "",
        f"- Path: `{display_path}`",
        f"- Person: `{settings.person_id}`",
        f"- Nodes: {sum(row['n'] for row in labels)}",
        f"- Relationships: {sum(row['n'] for row in rels)}",
        "",
        "## Nodes",
        "",
        "| Label | Count |",
        "|---|---:|",
    ]
    for row in labels:
        lines.append(f"| {row['labels'][0]} | {row['n']} |")
    lines += ["", "## Relationships", "", "| Type | Count |", "|---|---:|"]
    for row in rels:
        lines.append(f"| {row['type']} | {row['n']} |")

    lines += [
        "",
        "## The demo question",
        "",
        "> Why has my energy been lower, and what could I test?",
        "",
        "### Association",
        "",
        pattern["summary"],
        "",
        f"- Window: {pattern['window']['startDate']} to {pattern['window']['endDate']}",
        f"- Caffeine days: {pattern['n']['caffeineDays']} "
        f"({pattern['n']['onsetCaffeine']} with a sleep outcome)",
        f"- No-caffeine days: {pattern['n']['noCaffeineDays']} "
        f"({pattern['n']['onsetNoCaffeine']} with a sleep outcome)",
        f"- Onset difference: {pattern['deltaOnsetMin']:.1f} min "
        f"(likely range {pattern['ciOnset']['low']:.1f} to {pattern['ciOnset']['high']:.1f})",
        f"- Energy difference: {pattern['deltaEnergy']:+.2f} points",
        "",
        "### The experiment it led to",
        "",
        result["summary"],
        "",
        f"- Status: **{result['status']}**",
        f"- Baseline n: {result['baseline']['n']}, intervention n: {result['intervention']['n']}",
        f"- Adherence: {result['adherenceRate']:.0%}",
        f"- Confounders in the intervention window: {', '.join(result['confounders']) or 'none'}",
        "",
        "### Evidence path",
        "",
        "One walk from the insight to the days and observations behind it:",
        "",
        "```cypher",
        "MATCH (i:Insight {id: 'insight-caffeine-sleep-energy'})",
        "      -[:SUPPORTED_BY]->(w:EvidenceWindow)",
        "      -[:CONTAINS]->(d:Day)",
        "OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)",
        "OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)",
        "OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)",
        "RETURN d.date, h.type, s.onsetMin, m.energy",
        "```",
        "",
        f"- Evidence days: {len(evidence['days']) if evidence else 0}",
        "",
        "### What to test next",
        "",
    ]
    for item in next_items:
        lines.append(
            f"- **{item['statement']}** (score {item['score']}; "
            f"{'; '.join(item['reasons']) or 'no extra signal'})"
        )

    lines += [
        "",
        "## Why this is a graph",
        "",
        "```mermaid",
        "flowchart LR",
        "  P((Person)) -->|HAS_DAY| D((Day))",
        "  D -->|NEXT_DAY| D2((Next day))",
        "  D -->|HAS_HABIT| H((HabitEvent))",
        "  D -->|HAS_MOOD| M((MoodEntry))",
        "  D2 -->|HAS_SLEEP| S((SleepSession))",
        "  E((Experiment)) -->|HAS_PHASE| PH((Phase))",
        "  PH -->|INCLUDES_DAY| D",
        "  R((Result)) -->|DERIVED_FROM| W((EvidenceWindow))",
        "  W -->|CONTAINS| D",
        "  I((Insight)) -->|SUPPORTED_BY| W",
        "```",
        "",
        "The same `Day` takes part in the habit path, the sleep path, the experiment",
        "window and the evidence window. That shared node is the context.",
        "",
    ]
    out = Path(__file__).resolve().parent.parent / "docs" / "GRAPH_REPORT.md"
    out.write_text("\n".join(lines))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
