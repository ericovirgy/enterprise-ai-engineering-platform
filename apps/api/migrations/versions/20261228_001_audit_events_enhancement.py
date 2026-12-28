"""Add missing columns to audit_events table.

Revision ID: 20261228_001
Revises: 20261227_001
Create Date: 2026-12-28 14:00:00.000000

"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20261228_001"
down_revision = "20261227_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add missing columns to audit_events table."""
    # Add tenant_id column
    op.add_column(
        "audit_events",
        sa.Column("tenant_id", sa.Integer(), nullable=True),
    )
    # Add user_id (actor) column
    op.add_column(
        "audit_events",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )
    # Add resource_type column
    op.add_column(
        "audit_events",
        sa.Column("resource_type", sa.String(100), nullable=True),
    )
    # Add resource_id column
    op.add_column(
        "audit_events",
        sa.Column("resource_id", sa.Integer(), nullable=True),
    )
    # Add outcome column
    op.add_column(
        "audit_events",
        sa.Column("outcome", sa.String(100), nullable=True),
    )
    # Add correlation_id column
    op.add_column(
        "audit_events",
        sa.Column("correlation_id", sa.String(100), nullable=True),
    )


def downgrade() -> None:
    """Remove added columns from audit_events table (additive only)."""
    op.drop_column("audit_events", "correlation_id")
    op.drop_column("audit_events", "outcome")
    op.drop_column("audit_events", "resource_id")
    op.drop_column("audit_events", "resource_type")
    op.drop_column("audit_events", "user_id")
    op.drop_column("audit_events", "tenant_id")
