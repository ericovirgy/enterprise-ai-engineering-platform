"""Create model registry table.

Revision ID: 20261229_001
Revises: 20261228_001
Create Date: 2026-12-29 14:00:00.000000

"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20261229_001"
down_revision = "20261228_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create model_registry table."""
    op.create_table(
        "model_registry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("model_identifier", sa.String(100), nullable=False),
        sa.Column("model_type", sa.String(50), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=True),
        sa.Column("embedding_dimension", sa.Integer(), nullable=True),
        sa.Column("context_size", sa.Integer(), nullable=True),
        sa.Column("capabilities", sa.JSON(), nullable=True),
        sa.Column("classification", sa.String(20), nullable=True, default="local"),
        sa.Column("availability_status", sa.String(20), nullable=True, default="available"),
        sa.Column("context_window", sa.Integer(), nullable=True),
        sa.Column("configuration_metadata", sa.JSON(), nullable=True),
        sa.Column("availability", sa.Boolean(), nullable=True, default=True),
        sa.Column("date_registered", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("last_verification_date", sa.DateTime(), nullable=True),
        sa.Column("tenant_id", sa.Integer(), nullable=True),
        sa.Column("owner", sa.String(100), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_identifier", "tenant_id", name="uq_model_identifier_tenant"),
    )
    # Create index for tenant isolation
    op.create_index(
        "ix_model_registry_tenant_id", "model_registry", ["tenant_id"]
    )
    # Create index for model type lookup
    op.create_index(
        "ix_model_registry_model_type", "model_registry", ["model_type"]
    )


def downgrade() -> None:
    """Remove model_registry table (additive only - preserves data)."""
    op.drop_index("ix_model_registry_model_type", table_name="model_registry")
    op.drop_index("ix_model_registry_tenant_id", table_name="model_registry")
    op.drop_table("model_registry")