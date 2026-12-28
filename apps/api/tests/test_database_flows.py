"""Integration tests against a real, disposable PostgreSQL with pgvector.

Ollama is replaced by deterministic fakes, so these tests prove persistence,
permissions and workflow behaviour, not model quality.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from conftest import as_user
from sqlalchemy import select, text

from enterprise_platform.database import get_db, get_session_factory
from enterprise_platform.database.models import AgentApproval, DemoTicket, Tenant
from enterprise_platform.domains.knowledge import service as knowledge

pytestmark = pytest.mark.usefixtures("db_ready")

OPERATOR, APPROVER = as_user("demo-operator"), as_user("demo-approver")
ADMIN, OTHER = as_user("demo-admin"), as_user("demo-other-tenant")
INCIDENT = {"incident_id": "INC-1", "title": "Link down", "description": "Synthetic outage"}


def count(model) -> int:
    with get_session_factory()() as db:
        return len(db.scalars(select(model)).all())


def test_session_dependency_commits_and_rolls_back():
    generator = get_db()
    session = next(generator)
    session.add(Tenant(name="rolled-back"))
    session.flush()
    with pytest.raises(RuntimeError):
        generator.throw(RuntimeError("boom"))
    assert count(Tenant) == 2


def test_governance_crud_dashboard_and_tenant_isolation(client):
    params = {"system_identifier": "SYS-9", "name": "Bot"}
    created = client.post("/api/v1/governance/ai-systems", params=params, headers=OPERATOR)
    assert created.status_code == 201, created.text
    system_id = created.json()["id"]
    duplicate = client.post("/api/v1/governance/ai-systems", params=params, headers=OPERATOR)
    assert duplicate.status_code == 409

    risk = client.post(
        "/api/v1/governance/risks",
        params={"ai_system_id": system_id, "risk_identifier": "R-9", "title": "Drift",
                "likelihood": 4, "impact": 4, "target_date": "2027-01-31"},
        headers=OPERATOR,
    )
    assert risk.status_code == 201, risk.text
    assert risk.json()["inherent_risk"] == 16

    control = client.post(
        "/api/v1/governance/controls",
        params={"control_id": "C-001", "framework": "INTERNAL", "control_title": "Own copy"},
        headers=OTHER,
    )
    assert control.status_code == 201, control.text

    summary = client.get("/api/v1/governance/dashboard/summary", headers=OPERATOR).json()
    assert summary["total_ai_systems"] == 2 and summary["total_risks"] == 2
    assert summary["controls_by_state"] == {"implemented": 1}

    assert client.get("/api/v1/governance/ai-systems", headers=OTHER).json() == []
    hidden = client.get(f"/api/v1/governance/ai-systems/{system_id}", headers=OTHER)
    assert hidden.status_code == 404
    cross = client.post(
        "/api/v1/governance/risks",
        params={"ai_system_id": system_id, "risk_identifier": "X", "title": "cross-tenant"},
        headers=OTHER,
    )
    assert cross.status_code == 404
    forbidden = client.post("/api/v1/governance/ai-systems", params=params, headers=APPROVER)
    assert forbidden.status_code == 403


def start_run(client) -> dict:
    response = client.post("/api/v1/agents/runs", json=INCIDENT, headers=OPERATOR)
    assert response.status_code == 201, response.text
    return response.json()


def test_run_waits_for_approval_then_executes_once(client):
    run = start_run(client)
    assert run["status"] == "WAITING_FOR_APPROVAL" and count(DemoTicket) == 0
    url = f"/api/v1/approvals/{run['approval_id']}"

    assert client.post(f"{url}/approve", headers=OPERATOR).status_code == 403
    assert client.post(f"{url}/approve", headers=OTHER).status_code == 404
    assert client.get(url, headers=OTHER).status_code == 404
    assert count(DemoTicket) == 0

    approved = client.post(f"{url}/approve", headers=APPROVER)
    assert approved.status_code == 200, approved.text
    assert approved.json()["run_status"] == "COMPLETED"
    assert approved.json()["tool_result"]["ticket_id"].startswith("TCK-")
    assert count(DemoTicket) == 1

    assert client.post(f"{url}/approve", headers=APPROVER).status_code == 409
    assert count(DemoTicket) == 1
    stored = client.get(f"/api/v1/agents/runs/{run['run_id']}", headers=OPERATOR).json()
    assert stored["status"] == "COMPLETED"
    actions = {
        e["action"]
        for e in client.get("/api/v1/audit-events", headers=APPROVER).json()["events"]
    }
    assert {"agent.tool.proposed", "agent.approval.approve", "agent.run.finished"} <= actions


def test_rejection_executes_nothing(client):
    run = start_run(client)
    rejected = client.post(f"/api/v1/approvals/{run['approval_id']}/reject", headers=APPROVER)
    assert rejected.json()["run_status"] == "REJECTED"
    assert count(DemoTicket) == 0


def test_requester_cannot_self_approve_and_expired_approvals_fail(client):
    run = client.post("/api/v1/agents/runs", json=INCIDENT, headers=ADMIN).json()
    url = f"/api/v1/approvals/{run['approval_id']}/approve"
    assert client.post(url, headers=ADMIN).status_code == 403

    with get_session_factory()() as db:
        approval = db.scalars(select(AgentApproval)).one()
        approval.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    assert client.post(url, headers=APPROVER).status_code == 410
    assert count(DemoTicket) == 0


def test_tampered_arguments_are_not_executed(client):
    run = start_run(client)
    with get_session_factory()() as db:
        db.execute(text("UPDATE agent_approvals SET argument_hash = repeat('0', 64)"))
        db.commit()
    result = client.post(f"/api/v1/approvals/{run['approval_id']}/approve", headers=APPROVER)
    assert result.json()["run_status"] == "FAILED"
    assert count(DemoTicket) == 0


@pytest.fixture
def fake_models(monkeypatch):
    monkeypatch.setattr(knowledge, "embed_texts", lambda texts: [[1.0] * 1024 for _ in texts])
    monkeypatch.setattr(knowledge, "generate_answer", lambda prompt: "Restart the router [1].")


def upload(client, headers=OPERATOR):
    files = {"file": ("runbook.md", b"# Router\n\nRestart the router after outages.")}
    return client.post("/v1/knowledge/documents", files=files, headers=headers)


@pytest.mark.parametrize("mode", ["lexical", "vector", "hybrid"])
def test_knowledge_search_respects_permissions(client, fake_models, mode):
    created = upload(client)
    assert created.status_code == 201, created.text
    assert created.json()["processing_status"] == "COMPLETED"
    document_id = created.json()["document_id"]
    assert upload(client).json()["duplicate"] is True

    body = {"query": "restart router", "mode": mode}

    def hits(headers):
        return client.post("/v1/knowledge/search", json=body, headers=headers).json()["results"]

    assert hits(OPERATOR) and not hits(APPROVER) and not hits(OTHER)
    access = f"/v1/knowledge/documents/{document_id}/access"
    assert client.put(access, json={"user_id": 2}, headers=OTHER).status_code == 404
    assert client.put(access, json={"user_id": 2}, headers=OPERATOR).status_code == 200
    assert hits(APPROVER) and not hits(OTHER)
    client.put(access, json={"user_id": 2, "allow": False}, headers=OPERATOR)
    assert not hits(APPROVER)


def test_grounded_answer_cites_only_accessible_documents(client, fake_models):
    upload(client)
    body = {"query": "restart router"}
    answer = client.post("/v1/knowledge/query", json=body, headers=OPERATOR).json()
    assert answer["grounded"] and answer["citations"][0]["document_title"] == "runbook.md"
    other = client.post("/v1/knowledge/query", json=body, headers=OTHER).json()
    assert not other["grounded"] and other["citations"] == []


def test_model_outage_is_reported_not_hidden(client, monkeypatch):
    def unavailable(texts):
        raise knowledge.ModelUnavailable("Embedding model unavailable")

    monkeypatch.setattr(knowledge, "embed_texts", unavailable)
    assert upload(client).status_code == 503
    documents = client.get("/v1/knowledge/documents", headers=OPERATOR).json()["documents"]
    assert [d["processing_status"] for d in documents] == ["FAILED"]
