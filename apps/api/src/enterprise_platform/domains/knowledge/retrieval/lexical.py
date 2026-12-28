"""PostgreSQL full-text search (language-neutral 'simple' configuration)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from enterprise_platform.domains.knowledge.models import KnowledgeChunk, KnowledgeDocument
from enterprise_platform.domains.knowledge.retrieval.permissions import readable_by


def lexical_search(db: Session, query: str, user: dict[str, Any], limit: int) -> list[tuple]:
    terms = [t for t in re.findall(r"\w+", query) if len(t) > 2]
    if not terms:
        return []
    tsquery = func.websearch_to_tsquery("simple", " or ".join(terms))
    tsvector = func.to_tsvector("simple", KnowledgeChunk.extracted_content)
    score = func.ts_rank_cd(tsvector, tsquery)
    stmt = (
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(readable_by(user), tsvector.op("@@")(tsquery))
        .order_by(score.desc(), KnowledgeChunk.id)
        .limit(limit)
    )
    return [tuple(row) for row in db.execute(stmt)]
