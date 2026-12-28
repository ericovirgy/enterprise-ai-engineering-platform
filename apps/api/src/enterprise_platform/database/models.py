"""Platform, audit and agent runtime models (mirror the Alembic migrations)."""

from __future__ import annotations

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from enterprise_platform.database import Base


def _created() -> Column:
    return Column(DateTime(timezone=True), server_default=func.now())


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    is_active = Column(Integer, default=1)
    created_at = _created()
    updated_at = _created()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True)
    full_name = Column(String(255))
    is_active = Column(Integer, default=1)
    is_superuser = Column(Integer, default=0)
    created_at = _created()
    updated_at = _created()


class TenantMember(Base):
    __tablename__ = "tenant_members"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(100), nullable=False)
    joined_at = _created()


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, index=True)
    user_id = Column(Integer)
    action = Column(String(255), nullable=False)
    resource_type = Column(String(100))
    resource_id = Column(Integer)
    details = Column(JSON)
    outcome = Column(String(100))
    correlation_id = Column(String(100))
    created_at = _created()


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True)
    run_id = Column(String(64), unique=True, nullable=False)
    thread_id = Column(String(64), nullable=False)
    tenant_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer)
    agent_id = Column(String(100), nullable=False)
    workflow_version = Column(String(32), default="1.0.0")
    status = Column(String(32), default="PENDING")
    current_node = Column(String(100))
    tool_proposal = Column(String(100))
    approval_state = Column(String(32), default="PENDING")
    tool_arguments = Column(JSON)
    tool_result = Column(JSON)
    error = Column(Text)
    created_at = _created()
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AgentApproval(Base):
    __tablename__ = "agent_approvals"

    id = Column(Integer, primary_key=True)
    approval_id = Column(String(64), unique=True, nullable=False)
    run_id = Column(String(64), nullable=False)
    tenant_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer)
    tool_name = Column(String(100), nullable=False)
    risk_level = Column(String(16), nullable=False)
    approved_arguments = Column(JSON, nullable=False)
    argument_hash = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    approver_user_id = Column(Integer)
    approval_outcome = Column(String(16), default="PENDING")
    used_for_run_id = Column(String(64))
    created_at = _created()


class AgentAction(Base):
    __tablename__ = "agent_actions"

    id = Column(Integer, primary_key=True)
    run_id = Column(String(64), nullable=False)
    tenant_id = Column(Integer, nullable=False, index=True)
    action_type = Column(String(32), nullable=False)
    tool_name = Column(String(100))
    arguments = Column(JSON)
    result = Column(JSON)
    status = Column(String(16), default="PENDING")
    executed_at = Column(DateTime(timezone=True))
    created_at = _created()


class DemoTicket(Base):
    __tablename__ = "demo_tickets"

    id = Column(Integer, primary_key=True)
    ticket_id = Column(String(64), unique=True, nullable=False)
    tenant_id = Column(Integer, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(32), default="OPEN")
    assigned_user_id = Column(Integer)
    related_run_id = Column(String(64))
    created_at = _created()
    resolved_at = Column(DateTime(timezone=True))
