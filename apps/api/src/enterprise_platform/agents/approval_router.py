"""Human approval API: tenant-bound, role-checked, single-use and expiring."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.orm import Session

from enterprise_platform.agents.runtime import run_workflow
from enterprise_platform.core.audit import record_audit
from enterprise_platform.core.auth import get_current_user, require_role
from enterprise_platform.database import get_db
from enterprise_platform.database.models import AgentAction, AgentApproval, AgentRun

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])
approver = require_role("approver")


def serialize(approval: AgentApproval) -> dict[str, Any]:
    return {
        "approval_id": approval.approval_id,
        "run_id": approval.run_id,
        "tenant_id": approval.tenant_id,
        "user_id": approval.user_id,
        "tool_name": approval.tool_name,
        "risk_level": approval.risk_level,
        "approved_arguments": approval.approved_arguments,
        "argument_hash": approval.argument_hash,
        "expires_at": approval.expires_at.isoformat(),
        "approver_user_id": approval.approver_user_id,
        "approval_outcome": approval.approval_outcome,
        "used_for_run_id": approval.used_for_run_id,
        "created_at": approval.created_at.isoformat() if approval.created_at else None,
    }


def _find(db: Session, approval_id: str, tenant_id: int, lock: bool = False) -> AgentApproval:
    stmt = select(AgentApproval).where(
        AgentApproval.approval_id == approval_id, AgentApproval.tenant_id == tenant_id
    )
    approval = db.scalars(stmt.with_for_update() if lock else stmt).first()
    if approval is None:
        raise HTTPException(404, "Approval not found")
    return approval


@router.get("")
def list_approvals(
    db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    stmt = (
        select(AgentApproval)
        .where(AgentApproval.tenant_id == user["tenant_id"])
        .order_by(AgentApproval.id.desc())
        .limit(200)
    )
    return {"approvals": [serialize(a) for a in db.scalars(stmt)]}


@router.get("/{approval_id}")
def get_approval(
    approval_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    return serialize(_find(db, approval_id, user["tenant_id"]))


def _decide(db: Session, user: dict, approval_id: str, decision: str) -> dict[str, Any]:
    approval = _find(db, approval_id, user["tenant_id"], lock=True)
    if approval.approval_outcome != "PENDING":
        raise HTTPException(409, "Approval already decided")
    if approval.user_id == user["user_id"]:
        raise HTTPException(403, "Requesters cannot decide their own approval")

    run = db.scalars(select(AgentRun).where(AgentRun.run_id == approval.run_id)).one()
    if approval.expires_at <= datetime.now(UTC):
        approval.approval_outcome = run.approval_state = run.status = "EXPIRED"
        db.commit()
        raise HTTPException(410, "Approval expired")

    approval.approval_outcome = run.approval_state = decision
    approval.approver_user_id = user["user_id"]
    action = "APPROVE" if decision == "APPROVED" else "REJECT"
    db.add(
        AgentAction(
            run_id=approval.run_id,
            tenant_id=approval.tenant_id,
            action_type=action,
            tool_name=approval.tool_name,
            arguments=approval.approved_arguments,
            status="COMPLETED",
        )
    )
    record_audit(
        db, user, f"agent.approval.{action.lower()}",
        resource_type="agent_approval", resource_id=approval.id,
        correlation_id=approval.run_id,
    )
    db.commit()

    try:
        run_workflow(run.thread_id, Command(resume=decision))
    except Exception:
        logger.exception("Resume of run %s failed", run.run_id)
        run.status, run.error = "FAILED", "Workflow resume failed"
        db.commit()
        raise HTTPException(500, "Decision recorded but the workflow failed to resume") from None

    db.refresh(run)
    return {
        "approval_id": approval_id,
        "status": decision.lower(),
        "run_id": run.run_id,
        "run_status": run.status,
        "tool_result": run.tool_result,
    }


@router.post("/{approval_id}/approve")
def approve_approval(
    approval_id: str, db: Session = Depends(get_db), user: dict = Depends(approver)
) -> dict[str, Any]:
    return _decide(db, user, approval_id, "APPROVED")


@router.post("/{approval_id}/reject")
def reject_approval(
    approval_id: str, db: Session = Depends(get_db), user: dict = Depends(approver)
) -> dict[str, Any]:
    return _decide(db, user, approval_id, "REJECTED")
