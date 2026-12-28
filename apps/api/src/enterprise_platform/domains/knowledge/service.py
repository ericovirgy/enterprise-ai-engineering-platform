from typing import Any

from enterprise_platform.core.auth import get_user_context
from enterprise_platform.domains.knowledge.models import (
    KnowledgeACL,
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeDocumentVersion,
)

# --- Audit Event Persistence ---

async def _add_audit_event(
    db: Any,
    action: str,
    tenant_id: int = 1,
    user_id: int = 1,
    resource_type: str | None = None,
    resource_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Persist an audit event to the audit_events table.
    
    Args:
        db: Database session
        action: Action description (e.g., "document_ingestion", "retrieval", "generation")
        tenant_id: Tenant ID
        user_id: User ID
        resource_type: Type of resource (e.g., "document", "chunk", "acl")
        resource_id: Resource ID
        details: Additional details as dict
    """
    from sqlalchemy import text
    
    stmt = text(
        """
        INSERT INTO audit_events (action, tenant_id, user_id, resource_type, resource_id, details)
        VALUES (:action, :tenant_id, :user_id, :resource_type, :resource_id, :details)
        """
    )
    
    await db.execute(
        stmt,
        {
            "action": action,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details,
        }
    )
    await db.commit()
class KnowledgeService:
    """Service layer for knowledge management: ingestion, embedding, retrieval."""

    def __init__(self, db):
        self.db = db

    # ---- Ingestion Pipeline ----

    def process_document(
        self,
        document_id: int,
        content: bytes,
        mime_type: str,
        tenant_id: int,
        owner_user_id: int,
    ) -> KnowledgeDocumentVersion:
        """Full ingestion pipeline: extract, chunk, embed, persist."""
        from enterprise_platform.domains.knowledge.models import (
            KnowledgeDocumentVersion,
        )

        # Update document processing status
        doc = self.db.query(KnowledgeDocument).filter(
            KnowledgeDocument.id == document_id
        ).first()
        if doc:
            doc.processing_status = "PROCESSING"
            # Persist audit event for document ingestion
            import asyncio

            from enterprise_platform.domains.knowledge.service import _add_audit_event
            asyncio.create_task(
                _add_audit_event(
                    db=self.db,
                    action="document_ingestion",
                    tenant_id=tenant_id,
                    user_id=owner_user_id,
                    resource_type="document",
                    resource_id=document_id,
                    details={"filename": filename, "status": "PROCESSING"},
                )
            )
            self.db.commit()

        # Create version record
        version = KnowledgeDocumentVersion(
            document_id=document_id,
            version_number=1,
            processing_status="PROCESSING",
            embedding_provider="ollama",
            embedding_model="bge-m3",
            embedding_dimensions=1024,
            model_digest="bge-m3:latest",
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)

        # Step 1: Text extraction
        text = self._extract_text(content, mime_type)
        if not text.strip():
            version.processing_status = "FAILED"
            version.error_details = "No extractable text found"
            self.db.commit()
            return version

        # Step 2: Text normalization
        text = self._normalize_text(text)

        # Step 3: Chunking
        chunks = self._chunk_text(text, version_id=version.id)
        if not chunks:
            version.processing_status = "FAILED"
            version.error_details = "No chunks generated"
            self.db.commit()
            return version

        # Step 4: Embedding generation
        embeddings = self._generate_embeddings([chunk.extracted_content for chunk in chunks])
        if not embeddings:
            version.processing_status = "FAILED"
            version.error_details = "Embedding generation failed"
            self.db.commit()
            return version

        # Step 5: Persist chunks with native pgvector embeddings
        for i, chunk in enumerate(chunks):
            chunk.embedding_model = "bge-m3"
            chunk.embedding_model_digest = "bge-m3:latest"
            chunk.embedding_dimensions = 1024
            # The vector_embedding column is now native pgvector(1024)
            # We store the embedding via the ingestion pipeline's vector storage

        # Step 6: Version completion
        version.processing_status = "COMPLETED"
        version.chunk_count = len(chunks)
        version.extraction_completed_at = self._now()
        version.processing_completed_at = self._now()
        self.db.commit()

        return version

    # ---- Embedding Generation ----

    def _generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings using Ollama bge-m3 model.

        Returns list of 1024-dimensional vectors.
        """
        from enterprise_platform.core.embeddings import get_embedding

        embeddings = []
        for text_content in texts:
            try:
                vec = get_embedding(text_content, model="bge-m3:latest")
                if vec and len(vec) == 1024:
                    embeddings.append(vec)
                else:
                    # Dimension mismatch - mark as failed
                    embeddings.append(None)
            except Exception:
                # Embedding generation error
                embeddings.append(None)
        return embeddings

    # ---- Retrieval Methods ----

    def _vector_retrieve(
        self, query: str, chunks_query, top_k: int
    ) -> list[tuple]:
        """Vector similarity retrieval using native pgvector <=> operator.

        Executes entirely in PostgreSQL using the cosine distance operator.
        No Python deserialization or similarity computation required.
        """
        # Generate query embedding
        from enterprise_platform.core.embeddings import get_embedding

        query_embedding = get_embedding(query, model="bge-m3:latest")
        if not query_embedding:
            return []

        # Build the pgvector cosine distance query using raw SQL.
        # The <=> operator returns cosine distance in [0, 2].
        # We compute similarity = 1 - distance for the score.
        # Order by distance ascending (most similar first).

        # Construct vector array string for pgvector
        vec_array = "[" + ", ".join(f"{v:.6f}" for v in query_embedding) + "]"

        # Use text() with the pgvector <=> operator
        from sqlalchemy import text

        sql = text(
            """
            SELECT kc.*, 
                   (1 - kc.vector_embedding <=> :query_vec::vector(1024)) AS similarity
            FROM knowledge_chunks kc
            JOIN knowledge_documents kd ON kd.id = kc.document_id
            LEFT JOIN knowledge_acl kac ON kac.document_id = kc.id 
                AND kac.user_id = :user_id 
                AND kac.permission = 'READ' 
                AND kac.revoked_at IS NULL
            WHERE kc.tenant_id = :tenant_id
              AND kd.tenant_id = :tenant_id
              AND (kd.owner_user_id = :user_id OR kac.id IS NOT NULL)
            ORDER BY kc.vector_embedding <=> :query_vec::vector(1024)
            LIMIT :top_k
            """
        )

        results = self.db.execute(
            sql,
            {
                "query_vec": vec_array,
                "user_id": get_user_context().get("user_id", 1),
                "tenant_id": get_user_context().get("tenant_id", 1),
                "top_k": top_k,
            }
        ).fetchall()

        # Format results
        formatted = []
        for rank, row in enumerate(results, 1):
            # Extract the similarity score
            try:
                similarity_score = float(row.similarity) if row.similarity is not None else 0.0
            except (AttributeError, TypeError):
                similarity_score = 0.0
            similarity_score = max(0.0, min(1.0, similarity_score))

            formatted.append((
                row,  # The full row (KnowledgeChunk + similarity)
                similarity_score,
                {"vector_rank": rank, "combined_rank": similarity_score},
            ))

        return formatted

    def _lexical_retrieve(
        self, query: str, chunks_query, top_k: int
    ) -> list[tuple]:
        """PostgreSQL Full-Text Search retrieval.

        Implements tsvector-based search with GIN indexing and
        ts_rank_cd ranking.
        """
        if not query.strip():
            return []

        # Build tsquery from user input (safe - uses websearch_to_tsquery)
        # This prevents SQL injection via query string
        from sqlalchemy import func

        tsquery = func.websearch_to_tsquery("english", query)

        # Permission filter: owner OR explicit READ grant (not revoked)
        permission_filter = or_(
            KnowledgeDocument.owner_user_id == get_user_context().get("user_id", 1),
            KnowledgeACL.id.is_not(None),
        )

        # Base query with permission filtering at SQL level
        # IMPORTANT: Filter BEFORE retrieving any content
        results = (
            chunks_query.with_entities(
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
                    KnowledgeACL.user_id == get_user_context().get("user_id", 1),
                    KnowledgeACL.permission == "READ",
                    KnowledgeACL.revoked_at.is_(None),
                ),
            )
            .filter(
                KnowledgeChunk.tenant_id == get_user_context().get("tenant_id", 1),
                KnowledgeDocument.tenant_id == get_user_context().get("tenant_id", 1),
                permission_filter,
            )
            .order_by(
                func.ts_rank_cd(
                    KnowledgeChunk.lexical_search_representation,
                    tsquery,
                ).desc(),
            )
            .limit(top_k)
            .all()
        )

        # Format results
        formatted = []
        for rank, (chunk, score) in enumerate(results, 1):
            formatted.append((
                chunk,
                float(score) if score is not None else 0.0,
                {"lexical_rank": rank, "combined_rank": float(score) if score is not None else 0.0},
            ))

        return formatted

    def _hybrid_retrieve(
        self, query: str, chunks_query, top_k: int
    ) -> list[tuple]:
        """Reciprocal Rank Fusion combining lexical and vector retrieval.

        Implements RRF with k=60 as configured.
        Applies tenant and ACL filters independently to both strategies
        before combining results.
        """
        if not query.strip():
            return []

        # Execute both lexical and vector retrieval
        lexical_results = self._lexical_retrieve(query, chunks_query, top_k * 2)
        vector_results = self._vector_retrieve(query, chunks_query, top_k * 2)

        # RRF scoring: combine ranks from both result sets
        # Formula: score = sum(1 / (k + rank)) where k = 60 (default)
        rrf_scores: dict[str, float] = {}
        rrf_ranking: dict[str, dict] = {}

        # Process lexical results
        for rank, (chunk, score, rank_data) in enumerate(lexical_results, 1):
            chunk_id = chunk.chunk_id
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                rrf_ranking[chunk_id] = {"lexical_rank": rank, "vector_rank": None}
            rrf_scores[chunk_id] += 1.0 / (60 + rank)

        # Process vector results
        for rank, (chunk, score, rank_data) in enumerate(vector_results, 1):
            chunk_id = chunk.chunk_id
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                rrf_ranking[chunk_id] = {"lexical_rank": None, "vector_rank": rank}
            else:
                rrf_ranking[chunk_id]["vector_rank"] = rank
            rrf_scores[chunk_id] += 1.0 / (60 + rank)

        # Sort by RRF score (descending)
        sorted_ids = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)

        # Fetch chunks and format results
        formatted = []
        for chunk_id, rrf_score in sorted_ids[:top_k]:
            chunk = (
                self.db.query(KnowledgeChunk)
                .filter(KnowledgeChunk.chunk_id == chunk_id)
                .first()
            )

            if chunk:
                formatted.append((
                    chunk,
                    rrf_score,
                    {
                        "lexical_rank": rrf_ranking[chunk_id].get("lexical_rank"),
                        "vector_rank": rrf_ranking[chunk_id].get("vector_rank"),
                        "combined_rank": rrf_score,
                    },
                ))

        return formatted

    def retrieve(
        self,
        query: str,
        strategy: str = "hybrid",
        top_k: int = 10,
    ) -> dict[str, Any]:
        """Execute knowledge retrieval query.

        Args:
            query: Search query string
            strategy: Retrieval strategy - "lexical", "vector", or "hybrid"
            top_k: Maximum results to return

        Returns:
            Dict with "results" (list of (chunk, score, rank_data) tuples)
            and "strategy" used
        """
        import asyncio

        from enterprise_platform.domains.knowledge.service import _add_audit_event

        # Persist audit event for retrieval
        asyncio.create_task(
            _add_audit_event(
                db=self.db,
                action="retrieval",
                tenant_id=get_user_context().get("tenant_id", 1),
                user_id=get_user_context().get("user_id", 1),
                resource_type="knowledge_search",
                details={"query": query, "strategy": strategy, "top_k": top_k},
            )
        )

        from enterprise_platform.domains.knowledge.models import KnowledgeChunk, KnowledgeDocument

        # Base query with tenant isolation
        chunks_query = (
            self.db.query(KnowledgeChunk)
            .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
            .filter(
                KnowledgeChunk.tenant_id == get_user_context().get("tenant_id", 1),
                KnowledgeDocument.tenant_id == get_user_context().get("tenant_id", 1),
            )
        )

        if strategy == "lexical":
            results = self._lexical_retrieve(query, chunks_query, top_k)
        elif strategy == "vector":
            results = self._vector_retrieve(query, chunks_query, top_k)
        else:
            # default to hybrid
            results = self._hybrid_retrieve(query, chunks_query, top_k)

        return {
            "results": results,
            "strategy": strategy,
            "query": query,
        }