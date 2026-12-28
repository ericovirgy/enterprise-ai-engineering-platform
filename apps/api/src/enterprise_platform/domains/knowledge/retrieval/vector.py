"""Cosine-distance search with pgvector."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from enterprise_platform.domains.knowledge.models import KnowledgeChunk, KnowledgeDocument
from enterprise_platform.domains.knowledge.retrieval.permissions import readable_by


def vector_search(
    db: Session, embedding: list[float], user: dict[str, Any], limit: int
) -> list[tuple]:
    stmt = (
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(readable_by(user))
        .order_by(KnowledgeChunk.vector_embedding.cosine_distance(embedding))
        .limit(limit)
    )
    return [tuple(row) for row in db.execute(stmt)]
