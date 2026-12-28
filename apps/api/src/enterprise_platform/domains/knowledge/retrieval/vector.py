"""Vector retrieval using pgvector cosine similarity.

Implements semantic search with permission filtering.
Uses the native pgvector <=> (cosine distance) operator for
similarity search entirely in PostgreSQL.
"""


import psycopg2
from psycopg2.extras import RealDictCursor


def _validate_embedding(embedding: list[float], dimensions: int = 1024) -> None:
    """Validate embedding vector before SQL usage.

    Ensures the embedding is suitable for pgvector operations.
    Raises ValueError if validation fails.

    Args:
        embedding: The embedding vector to validate
        dimensions: Expected number of dimensions (default 1024)

    Raises:
        ValueError: If embedding is invalid
    """
    if not isinstance(embedding, list):
        raise ValueError("Embedding must be a list")

    if len(embedding) != dimensions:
        raise ValueError(
            f"Embedding must have exactly {dimensions} dimensions, "
            f"got {len(embedding)}"
        )

    for i, value in enumerate(embedding):
        if not isinstance(value, (int, float)):
            raise ValueError(
                f"Embedding element at index {i} is not numeric: {type(value)}"
            )
        if isinstance(value, float):
            if value != value:  # NaN check
                raise ValueError(f"Embedding contains NaN at index {i}")
            if value == float('inf') or value == float('-inf'):
                raise ValueError(f"Embedding contains infinity at index {i}")


def get_sync_connection():
    """Get a synchronous psycopg2 connection for vector operations.

    Returns:
        psycopg2.connection: A synchronous database connection
    """
    return psycopg2.connect("host=127.0.0.1 dbname=enterprise_ai user=app_user")


class VectorRetriever:
    """pgvector cosine similarity retriever.
    
    Uses the native pgvector <=> (cosine distance) operator for
    similarity search entirely in PostgreSQL.
    The <=> operator returns cosine distance in [0, 2].
    Cosine similarity = 1 - distance, range [-1, 1].
    Scores are clamped to [0, 1] for the knowledge base use case.
    """

    def __init__(self, embedding_model: str = "bge-m3"):
        """Initialize the vector retriever.

        Args:
            embedding_model: Name of the embedding model to use
        """
        self.embedding_model = embedding_model

    def search(
        self,
        query: str,
        tenant_id: int,
        user_id: int,
        top_k: int = 10,
    ) -> list[tuple[dict, float, dict]]:
        """Execute vector similarity search with permission filtering.

        Executes the full RAG pipeline steps:
        1. Generate query embedding using the configured model
        2. Validate the embedding dimensions and numeric properties
        3. Perform pgvector cosine similarity search in PostgreSQL
        4. Apply tenant and ACL permission filtering in SQL
        5. Return ranked results with similarity scores

        The <=> operator returns cosine distance in [0, 2].
        Cosine similarity = 1 - distance, range [-1, 1].
        Scores are clamped to [0, 1] for the knowledge base use case.

        Uses psycopg2 direct execution with the <=> operator.
        The vec_array is constructed from the application's trusted embedding
        model output. All scalar values (tenant_id, user_id, top_k) are
        internal integers - safe to embed.

        Args:
            query: Search query string
            tenant_id: Tenant ID for isolation
            user_id: User ID for ACL filtering
            top_k: Maximum results to return

        Returns:
            List of (chunk_dict, similarity_score, rank_data) tuples
            Similarity score is cosine similarity in [0, 1] range
            Higher score = more similar

        Raises:
            ValueError: If query embedding is invalid or generation fails
        """
        if not query.strip():
            return []

        # Step 1: Generate query embedding
        try:
            from enterprise_platform.core.embeddings import get_embedding
            query_embedding = get_embedding(query, model=self.embedding_model)
        except Exception as e:
            raise ValueError(f"Embedding generation failed: {e}")

        if not query_embedding:
            raise ValueError("Embedding generation returned empty result")

        # Step 2: Validate the embedding
        try:
            _validate_embedding(query_embedding, dimensions=1024)
        except ValueError as e:
            raise ValueError(f"Embedding validation failed: {e}")

        # Step 3: Convert embedding to array format for pgvector
        # Use string array construction (safe: embedding from application's own model)
        vec_array = '[' + ','.join(str(v) for v in query_embedding) + ']'

        # Step 4: Execute SQL using psycopg2 directly
        # Use the <=> (cosine distance) operator. The vector cast ::vector(1024)
        # ensures proper type handling. All scalar values embedded are internal integers.
        conn = get_sync_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                sql = f"""
                    SELECT kc.*, 
                           kc.vector_embedding <=> '{vec_array}'::vector(1024) AS distance
                    FROM knowledge_chunks kc
                    JOIN knowledge_documents kd ON kd.id = kc.id
                    LEFT JOIN knowledge_acl kac ON kac.document_id = kc.id 
                        AND kac.user_id = {user_id} 
                        AND kac.permission = 'READ' 
                        AND kac.revoked_at IS NULL
                    WHERE kc.tenant_id = {tenant_id}
                      AND kd.tenant_id = {tenant_id}
                      AND (kd.owner_user_id = {user_id} OR kac.id IS NOT NULL)
                    ORDER BY kc.vector_embedding <=> '{vec_array}'::vector(1024)
                    LIMIT {top_k}
                """
                cur.execute(sql)
                results = cur.fetchall()
        finally:
            conn.close()

        # Step 5: Format results
        # Convert distance to similarity: similarity = 1 - distance, clamped [0, 1]
        formatted = []
        for rank, row in enumerate(results, 1):
            # Extract the distance from the computed column
            try:
                distance = float(row['distance']) if row['distance'] is not None else 2.0
            except (KeyError, TypeError, ValueError):
                distance = 2.0
            
            # Compute similarity = 1 - distance, clamped to [0, 1]
            similarity_score = 1.0 - distance
            similarity_score = max(0.0, min(1.0, similarity_score))

            # Convert row to dict for consistent chunk data format
            chunk_data = dict(row) if row else {}

            formatted.append((
                chunk_data,  # The chunk data as dict
                similarity_score,
                {"lexical_rank": None, "vector_rank": rank, "combined_rank": similarity_score},
            ))

        return formatted