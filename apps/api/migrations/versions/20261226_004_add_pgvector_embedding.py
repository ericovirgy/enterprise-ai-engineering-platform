"""Add native pgvector embedding column to knowledge_chunks.

Revision ID: 20261226_004
Revises: 20261226_003
Create Date: 2026-12-26 11:15:00.000000

"""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = "20261226_004"
down_revision = "20261226_003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add native pgvector column and migrate existing JSONB data."""
    # Add new VECTOR column nullable first, then migrate data, then make non-nullable
    op.add_column(
        "knowledge_chunks",
        sa.Column(
            "vector_embedding",
            Vector(1024),
            nullable=True,
        ),
    )

    # Migrate existing JSONB embeddings to native pgvector vectors
    op.execute(
        """
        UPDATE knowledge_chunks
        SET vector_embedding = vector_embedding::VECTOR(1024)
        FROM (
            SELECT id, vector_embedding::text::vector(1024) AS vector_embedding
            FROM knowledge_chunks
            WHERE vector_embedding IS NOT NULL
        ) sub
        WHERE knowledge_chunks.id = sub.id
        """
    )

    # Now make the column non-nullable
    op.alter_column("knowledge_chunks", "vector_embedding", nullable=False)


def downgrade() -> None:
    """Revert: make column nullable again, then remove."""
    op.alter_column("knowledge_chunks", "vector_embedding", nullable=True)
    op.drop_column("knowledge_chunks", "vector_embedding")