"""Hybrid retrieval combining lexical and vector search via Reciprocal Rank Fusion.

RRF formula: score = 1 / (k + rank), where k = 60 (default).
"""

from typing import Any


class HybridRetriever:
    """Combines lexical and vector retrieval using RRF."""
    
    def __init__(self, db, embedding_model: str = "bge-m3"):
        self.db = db
        self.embedding_model = embedding_model
        from enterprise_platform.domains.knowledge.retrieval.lexical import LexicalRetriever
        from enterprise_platform.domains.knowledge.retrieval.vector import VectorRetriever
        self.lexical = LexicalRetriever(db)
        self.vector = VectorRetriever(db, embedding_model)
    
    def search(
        self,
        query: str,
        tenant_id: int,
        user_id: int,
        top_k: int = 10,
        rrf_k: int = 60,
    ) -> list[tuple[Any, float, dict]]:
        """Execute hybrid search with RRF ranking.
        
        Args:
            query: Search query string
            tenant_id: Tenant ID for isolation
            user_id: User ID for ACL filtering
            top_k: Maximum results to return
            rrf_k: RRF constant (default 60)
            
        Returns:
            List of (chunk, combined_score, rank_data) tuples
        """
        if not query.strip():
            return []
        
        # Get results from both retrievers
        lexical_results = self.lexical.search(query, tenant_id, user_id, top_k * 2)
        vector_results = self.vector.search(query, tenant_id, user_id, top_k * 2)
        
        # RRF scoring: combine ranks from both result sets
        rrf_scores: dict[str, float] = {}
        rrf_ranking: dict[str, dict] = {}
        
        # Process lexical results
        for rank, (chunk, score, rank_data) in enumerate(lexical_results, 1):
            chunk_id = chunk.chunk_id
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                rrf_ranking[chunk_id] = {"lexical_rank": rank, "vector_rank": None}
            rrf_scores[chunk_id] += 1.0 / (rrf_k + rank)
        
        # Process vector results
        for rank, (chunk, score, rank_data) in enumerate(vector_results, 1):
            chunk_id = chunk.chunk_id
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                rrf_ranking[chunk_id] = {"lexical_rank": None, "vector_rank": rank}
            else:
                rrf_ranking[chunk_id]["vector_rank"] = rank
            rrf_scores[chunk_id] += 1.0 / (rrf_k + rank)
        
        # Sort by RRF score (descending)
        sorted_ids = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Fetch chunks and format results
        from enterprise_platform.domains.knowledge.models import KnowledgeChunk
        formatted = []
        for chunk_id, rrf_score in sorted_ids[:top_k]:
            chunk = self.db.query(KnowledgeChunk).filter(
                KnowledgeChunk.chunk_id == chunk_id
            ).first()
            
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