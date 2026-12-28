"""Lexical retrieval using PostgreSQL Full-Text Search.

Implements tsvector-based search with GIN indexing and ts_rank_cd ranking.
"""

from sqlalchemy import and_, func, or_

from enterprise_platform.domains.knowledge.models import (
    KnowledgeACL,
    KnowledgeChunk,
    KnowledgeDocument,
)


class LexicalRetriever:
    """PostgreSQL Full-Text Search retriever."""
    
    def __init__(self, db):
        self.db = db
    
    def search(
        self,
        query: str,
        tenant_id: int,
        user_id: int,
        top_k: int = 10,
    ) -> list:
        """Execute lexical search with permission filtering.
        
        Args:
            query: Search query string
            tenant_id: Tenant ID for isolation
            user_id: User ID for ACL filtering
            top_k: Maximum results to return
            
        Returns:
            List of (chunk, score, rank_data) tuples
        """
        if not query.strip():
            return []
        
        # Build tsquery from user input (safe - uses websearch_to_tsquery)
        # This prevents SQL injection via query string
        tsquery = func.websearch_to_tsquery("english", query)
        
        # Permission filter: owner OR explicit READ grant (not revoked)
        permission_filter = or_(
            KnowledgeDocument.owner_user_id == user_id,
            KnowledgeACL.id.is_not(None),
        )
        
        # Base query with permission filtering at SQL level
        # IMPORTANT: Filter BEFORE retrieving any content
        results = (
            self.db.query(
                KnowledgeChunk,
                func.ts_rank_cd(
                    KnowledgeChunk.lexical_search_representation,
                    tsquery,
                ).label("score"),
            )
            .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
            .outerjoin(
                KnowledgeACL,
                and_(
                    KnowledgeACL.document_id == KnowledgeChunk.document_id,
                    KnowledgeACL.user_id == user_id,
                    KnowledgeACL.permission == "READ",
                    KnowledgeACL.revoked_at.is_(None),
                ),
            )
            .filter(
                KnowledgeChunk.tenant_id == tenant_id,
                KnowledgeDocument.tenant_id == tenant_id,
                permission_filter,
            )
            .order_by(func.ts_rank_cd(
                KnowledgeChunk.lexical_search_representation,
                tsquery,
            ).desc())
            .limit(top_k)
            .all()
        )
        
        # Format results
        formatted = []
        for chunk, score in results:
            formatted.append((
                chunk,
                float(score) if score else 0.0,
                {"lexical_rank": len(formatted) + 1, "vector_rank": None},
            ))
        
        return formatted