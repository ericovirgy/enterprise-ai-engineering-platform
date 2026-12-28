from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_platform.core.config import get_settings
from enterprise_platform.database import async_session_factory
from enterprise_platform.database.models import AgentApproval, DemoTicket, Tenant, User
from enterprise_platform.agents.tool_registry import (
    get_tool,
    validate_tool_arguments,
    check_permission,
)
from enterprise_platform.core.database import get_engine

router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])


@router.get("", response_model=Dict[str, Any])
async list_approvals(
    tenant_id: Optional[int] = None,
) -> Dict[str, Any]:
    """List approvals, optionally filtered by tenant."""
    engine = get_engine()
    async with async_session_factory() as session:
        query = select(AgentApproval)
        if tenant_id is not None:
            query = query.where(AgentApproval.tenant_id == tenant_id)
        
        result = await session.execute(query.order_by(AgentApproval.created_at.desc()))
        approvals = result.scalars().all()
        
        return {
            "approvals": [
                {
                    "approval_id": a.approval_id,
                    "run_id": a.run_id,
                    "tenant_id": a.tenant_id,
                    "tool_name": a.tool_name,
                    "risk_level": a.risk_level,
                    "approval_outcome": a.approval_outcome,
                    "expires_at": a.expires_at.isoformat() if a.expires_at else None,
                    "created_at": a.created_at.isoformat() if a.created_at else None,
                }
                for a in approvals
            ]
        }


@router.get("/{approval_id}", response_model=Dict[str, Any])
async def get_approval(approval_id: str) -> Dict[str, Any]:
    """Get a specific approval by ID."""
    engine = get_engine()
    async with async_session_factory() as session:
        result = await session.execute(
            select(AgentApproval).where(AgentApproval.approval_id == approval_id)
        )
        approval = result.scalar_one_or_none()
        
        if approval is None:
            raise HTTPException(status_code=404, detail="Approval not found")
        
        return {
            "approval_id": approval.approval_id,
            "run_id": approval.run_id,
            "tenant_id": approval.tenant_id,
            "user_id": approval.user_id,
            "tool_name": approval.tool_name,
            "risk_level": approval.risk_level,
            "approved_arguments": approval.approved_arguments,
            "argument_hash": approval.argument_hash,
            "expires_at": approval.expires_at.isoformat() if approval.expires_at else None,
            "approver_user_id": approval.approver_user_id,
            "approval_outcome": approval.approval_outcome,
            "used_for_run_id": approval.used_for_run_id,
            "created_at": approval.created_at.isoformat() if approval.created_at else None,
        }


@router.post("/{approval_id}/approve", response_model=Dict[str, Any])
async def approve_approval(
    approval_id: str,
    approver_user_id: int,
) -> Dict[str, Any]:
    """Approve a pending approval."""
    engine = get_engine()
    async with async_session_factory() as session:
        result = await session.execute(
            select(AgentApproval).where(AgentApproval.approval_id == approval_id)
        )
        approval = result.scalar_one_or_none()
        
        if approval is None:
            raise HTTPException(status_code=404, detail="Approval not found")
        
        if approval.approval_outcome != "PENDING":
            return {
                "approval_id": approval_id,
                "status": "already_decided",
                "message": "Approval already decided",
            }
        
        # Verify the approver has authorization
        # In a real system, check against tenant admin roles
        approval.approval_outcome = "APPROVED"
        approval.approver_user_id = approver_user_id
        approval.used_for_run_id = None  # Will be set when workflow resumes
        
        # Record the action
        db_action = AgentAction(
            run_id=approval.run_id,
            tenant_id=approval.tenant_id,
            action_type="APPROVE",
            tool_name=approval.tool_name,
            arguments=approval.approved_arguments,
            status="COMPLETED",
        )
        session.add(db_action)
        
        # If the workflow was waiting for approval, it can now resume
        # The actual resume will be triggered by the run resume endpoint
        
        await session.commit()
        
        return {
            "approval_id": approval_id,
            "status": "approved",
            "message": "Approval recorded, workflow can now resume",
        }


@router.post("/{approval_id}/reject", response_model=Dict[str, Any])
async def reject_approval(
    approval_id: str,
    replacer_user_id: int,
) -> Dict[str, Any]:
    """Reject a pending approval."""
    engine = get_engine()
    async with async_session_factory() as session:
        result = await session.execute(
            select(AgentApproval).where(AgentApproval.approval_id == approval_id)
        )
        approval = result.scalar_one_or_none()
        
        if approval is None:
            raise HTTPException(status_code=404, detail="Approval not found")
        
        if approval.approval_outcome != "PENDING":
            return {
                "approval_id": approval_id,
                "status": "already_decided",
                "message": "Approval already decided",
            }
        
        # Record the rejection
        approval.approval_outcome = "REJECTED"
        approval.approver_user_id = replacer_user_id
        
        # Record the action
        db_action = AgentAction(
            run_id=approval.run_id,
            tenant_id=approval.tenant_id,
            action_type="REJECT",
            tool_name=approval.tool_name,
            status="COMPLETED",
        )
        session.add(db_action)
        
        await session.commit()
        
        return {
            "approval_id": approval_id,
            "status": "rejected",
            "message": "Approval rejected, workflow halted",
        }