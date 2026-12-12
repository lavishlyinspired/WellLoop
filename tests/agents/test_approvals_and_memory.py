"""Phases 2-4: additive migration, durable memory, and the approval gate."""
from __future__ import annotations

from wellloop import agents, approvals, migrations, tools


def test_migration_is_additive_versioned_and_idempotent(demo_store_path) -> None:
    from wellloop.store import open_store

    conn = open_store(demo_store_path)
    try:
        before = migrations.fingerprint(conn)
        first = migrations.apply(conn, demo_store_path)
        second = migrations.apply(conn, demo_store_path)

        assert migrations.current_version(conn) == migrations.SCHEMA_VERSION
        assert second["skipped"] is True
        after = migrations.fingerprint(conn)
        assert after["nodes"] == before["nodes"]
        assert after["relationships"] == before["relationships"]
        assert first["policy"].startswith("additive")
    finally:
        conn.close()


def test_proposal_requires_approval(migrated_store) -> None:
    before = migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"]

    proposal = approvals.create(
        migrated_store._conn,
        "demo-person",
        {"name": "Sleep test", "hypothesis": "Late screens delay my sleep", "behaviour": "no screens after 22:00"},
    )
    assert proposal["status"] == "pending"
    assert migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"] == before

    approved = approvals.approve(migrated_store._conn, "demo-person", proposal["id"])
    assert approved["experimentId"]
    assert migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"] == before + 1

    again = approvals.approve(migrated_store._conn, "demo-person", proposal["id"])
    assert again["reused"] is True
    assert migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"] == before + 1

    audits = migrated_store.execute("MATCH (a:AuditEvent) RETURN count(a) AS n")[0]["n"]
    assert audits >= 2


def test_reject_creates_nothing(migrated_store) -> None:
    before = migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"]
    proposal = approvals.create(
        migrated_store._conn,
        "demo-person",
        {"name": "Walk test", "hypothesis": "An evening walk improves my energy", "behaviour": "walk at 19:00"},
    )
    approvals.reject(migrated_store._conn, proposal["id"], "not now")
    assert migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"] == before
    assert approvals.get(migrated_store._conn, proposal["id"])["status"] == "rejected"


def test_investigation_is_remembered_and_recalled(migrated_store) -> None:
    result = agents.investigate(migrated_store, "demo-person", "Why has my energy been declining?")
    assert result["memoryStored"] is True

    stored = migrated_store.execute("MATCH (i:Investigation) RETURN count(i) AS n")[0]["n"]
    assert stored >= 1

    recalled = tools.invoke(
        "recall_investigations",
        migrated_store,
        "demo-person",
        {"question": "energy declining", "limit": 3},
    )
    assert recalled["ok"] is True
    assert recalled["data"]["count"] >= 1
    assert "energy" in recalled["data"]["investigations"][0]["question"].lower()


def test_agent_proposal_is_pending_not_created(migrated_store) -> None:
    before = migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"]
    result = agents.investigate(
        migrated_store, "demo-person", "Should I test no screens after 22:00?"
    )
    proposal = result["answer"].get("proposal")
    assert proposal and proposal["requiresApproval"] is True
    assert migrated_store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"] == before
    assert approvals.get(migrated_store._conn, proposal["id"])["status"] == "pending"


def test_evidence_quality_reports_dimensions() -> None:
    from wellloop.evidence import quality

    thin = quality.assess(sample_size=4, missing=0, window_days=30)
    usable = quality.assess(sample_size=14, missing=2, window_days=30, confounders=1)
    assert thin["level"] == "insufficient"
    assert usable["level"] == "usable"
    assert set(usable["dimensions"]) == {"sample", "missingness", "recency", "confounders", "effect"}


def test_embedding_provider_is_deterministic_and_offline() -> None:
    from wellloop import embeddings

    provider = embeddings.choose()
    assert provider.name == "hashed-trigram-256"
    a = provider.embed("evening walk")
    b = provider.embed("evening walk")
    c = provider.embed("morning coffee")
    assert a == b
    assert embeddings.similarity(a, b) > embeddings.similarity(a, c)
