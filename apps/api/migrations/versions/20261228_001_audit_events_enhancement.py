"""Add missing columns to audit_events table.

Revision ID: 20261228_001
Revises: 20261227_001
Create Date: 2026-12-28 14:00:00.000000

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "20261228_001"
down_revision = "20261227_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add outcome and correlation_id (the other columns exist since 20261226_001)."""
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS outcome VARCHAR(100)")
    op.execute("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS correlation_id VARCHAR(100)")


def downgrade() -> None:
    op.drop_column("audit_events", "correlation_id")
    op.drop_column("audit_events", "outcome")
