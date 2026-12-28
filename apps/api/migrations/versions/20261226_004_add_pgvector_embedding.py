"""Add native pgvector embedding column to knowledge_chunks.

Revision ID: 20261226_004
Revises: 20261226_003
Create Date: 2026-12-26 11:15:00.000000

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "20261226_004"
down_revision = "20261226_003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Convert the JSON embedding column to a native pgvector column, keeping data."""
    op.execute(
        "ALTER TABLE knowledge_chunks ALTER COLUMN vector_embedding "
        "TYPE vector(1024) USING vector_embedding::text::vector(1024)"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE knowledge_chunks ALTER COLUMN vector_embedding "
        "TYPE json USING vector_embedding::text::json"
    )
