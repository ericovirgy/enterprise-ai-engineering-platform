from __future__ import annotations

from enterprise_platform.core.database import Base
from sqlalchemy import (
    JSONB,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.sql import func


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), unique=True, nullable=False, index=True)
    thread_id = Column(String(64), nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    agent_id = Column(String(100), nullable=False)
    workflow_version = Column(String(32), default="1.0.0")
    status = Column(String(32), default="PENDING")  # PENDING, RUNNING, WAITING_FOR_APPROVAL, APPROVED, REJECTED, COMPLETED, FAILED
    current_node = Column(String(100), nullable=True)
    tool_proposal = Column(String(100), nullable=True)
    approval_state = Column(String(32), default="PENDING")  # PENDING, APPROVED, REJECTED, EXPIRED
    tool_arguments = Column(JSONB, nullable=True)
    tool_result = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        Index("ix_agent_runs_tenant", "tenant_id"),
        Index("ix_agent_runs_status", "status"),
        Index("ix_agent_runs_created", "created_at"),
    )


class AgentApproval(Base):
    __tablename__ = "agent_approvals"

    id = Column(Integer, primary_key=True, index=True)
    approval_id = Column(String(64), unique=True, nullable=False, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    tool_name = Column(String(100), nullable=False)
    risk_level = Column(String(16), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    approved_arguments = Column(JSONB, nullable=False)
    argument_hash = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    approver_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    approval_outcome = Column(String(16), default="PENDING")  # PENDING, APPROVED, REJECTED, EXPIRED
    used_for_run_id = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_agent_approvals_run", "run_id"),
        Index("ix_agent_approvals_tenant", "tenant_id"),
        Index("ix_agent_approvals_expires", "expires_at"),
    )


class AgentAction(Base):
    __tablename__ = "agent_actions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    action_type = Column(String(32), nullable=False)  # PROPOSE, APPROVE, REJECT, EXECUTE
    tool_name = Column(String(100), nullable=True)
    arguments = Column(JSONB, nullable=True)
    result = Column(JSONB, nullable=True)
    status = Column(String(16), default="PENDING")  # PENDING, COMPLETED, FAILED
    executed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_agent_actions_run", "run_id"),
        Index("ix_agent_actions_tenant", "tenant_id"),
        Index("ix_agent_actions_type", "action_type"),
    )


class DemoTicket(Base):
    __tablename__ = "demo_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(64), unique=True, nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(32), default="OPEN")  # OPEN, IN_PROGRESS, RESOLVED, CLOSED
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    related_run_id = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_demo_tickets_tenant", "tenant_id"),
        Index("ix_demo_tickets_status", "status"),
        Index("ix_demo_tickets_assigned", "assigned_user_id"),
    )