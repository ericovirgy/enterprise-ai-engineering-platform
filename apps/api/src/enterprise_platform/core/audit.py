"""Audit trail persistence."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from enterprise_platform.database.models import AuditEvent


def record_audit(
    db: Session,
    principal: dict[str, Any],
    action: str,
    *,
    resource_type: str | None = None,
    resource_id: int | None = None,
    outcome: str = "success",
    correlation_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Add an audit event to the caller's transaction (the caller commits)."""
    db.add(
        AuditEvent(
            tenant_id=principal["tenant_id"],
            user_id=principal["user_id"],
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            correlation_id=correlation_id,
            details=details,
        )
    )
