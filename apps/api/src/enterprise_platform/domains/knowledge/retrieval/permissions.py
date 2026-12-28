"""Document access rules, applied in SQL before any candidate is retrieved."""

from __future__ import annotations

from typing import Any

from sqlalchemy import and_, exists, or_

from enterprise_platform.domains.knowledge.models import KnowledgeACL, KnowledgeDocument


def readable_by(user: dict[str, Any]):
    """Owner or active READ grant, always inside the caller's tenant."""
    granted = exists().where(
        KnowledgeACL.document_id == KnowledgeDocument.id,
        KnowledgeACL.user_id == user["user_id"],
        KnowledgeACL.permission == "READ",
        KnowledgeACL.revoked_at.is_(None),
    )
    return and_(
        KnowledgeDocument.tenant_id == user["tenant_id"],
        or_(KnowledgeDocument.owner_user_id == user["user_id"], granted),
    )
