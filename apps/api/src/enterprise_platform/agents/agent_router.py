"""Agent execution API. Tenant and user come from the authenticated principal."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from enterprise_platform.agents.runtime import run_workflow
from enterprise_platform.core.auth import get_current_user, require_role
from enterprise_platform.database import get_db
from enterprise_platform.database.models import AgentApproval, AgentRun

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class RunRequest(BaseModel):
    incident_id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2000)


def serialize_run(run: AgentRun) -> dict[str, Any]:
    return {
        "run_id": run.run_id,
        "tenant_id": run.tenant_id,
        "user_id": run.user_id,
        "agent_id": run.agent_id,
        "status": run.status,
        "current_node": run.current_node,
        "tool_proposal": run.tool_proposal,
        "approval_state": run.approval_state,
        "tool_arguments": run.tool_arguments,
        "tool_result": run.tool_result,
        "error": run.error,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "updated_at": run.updated_at.isoformat() if run.updated_at else None,
    }


def _find(db: Session, run_id: str, tenant_id: int) -> AgentRun:
    run = db.scalars(
        select(AgentRun).where(AgentRun.run_id == run_id, AgentRun.tenant_id == tenant_id)
    ).first()
    if run is None:
        raise HTTPException(404, "Agent run not found")
    return run


@router.post("/runs", status_code=201)
def start_agent_run(
    body: RunRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("operator")),
) -> dict[str, Any]:
    run_id = f"run_{uuid.uuid4().hex}"
    run = AgentRun(
        run_id=run_id,
        thread_id=run_id,
        tenant_id=user["tenant_id"],
        user_id=user["user_id"],
        agent_id="telecom_ops_assistant",
        status="PENDING",
    )
    db.add(run)
    db.commit()

    state = {
        "run_id": run_id,
        "tenant_id": user["tenant_id"],
        "user_id": user["user_id"],
        **body.model_dump(),
    }
    try:
        result = run_workflow(run_id, state)
    except Exception:
        logger.exception("Agent run %s failed", run_id)
        run.status, run.error = "FAILED", "Workflow execution failed"
        db.commit()
        raise HTTPException(500, "Workflow execution failed") from None

    db.refresh(run)
    if "__interrupt__" in result:
        run.status, run.current_node = "WAITING_FOR_APPROVAL", "human_approval"
        run.tool_proposal = result["tool_name"]
        run.tool_arguments = result["tool_arguments"]
        db.commit()
    approval_id = db.scalar(
        select(AgentApproval.approval_id).where(AgentApproval.run_id == run_id)
    )
    return {**serialize_run(run), "approval_id": approval_id}


@router.get("/runs")
def list_agent_runs(
    status: str | None = Query(None, max_length=32),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    stmt = select(AgentRun).where(AgentRun.tenant_id == user["tenant_id"])
    if status:
        stmt = stmt.where(AgentRun.status == status)
    runs = db.scalars(stmt.order_by(AgentRun.id.desc()).limit(200))
    return {"runs": [serialize_run(r) for r in runs]}


@router.get("/runs/{run_id}")
def get_agent_run(
    run_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    return serialize_run(_find(db, run_id, user["tenant_id"]))
