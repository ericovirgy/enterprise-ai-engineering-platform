"""Add agent runtime models.

Revision ID: 20261226_002
Revises: 20261226_001
Create Date: 2026-12-26 11:07:00.000000
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20261226_002"
down_revision = "20261226_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Run upgrades."""
    # Create agent_runs table
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("thread_id", sa.String(64), nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("agent_id", sa.String(100), nullable=False),
        sa.Column("workflow_version", sa.String(32), server_default="1.0.0"),
        sa.Column("status", sa.String(32), server_default="PENDING"),
        sa.Column("current_node", sa.String(100), nullable=True),
        sa.Column("tool_proposal", sa.String(100), nullable=True),
        sa.Column("approval_state", sa.String(32), server_default="PENDING"),
        sa.Column("tool_arguments", sa.JSON(), nullable=True),
        sa.Column("tool_result", sa.JSON(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_runs_tenant", "agent_runs", ["tenant_id"])
    op.create_index("ix_agent_runs_status", "agent_runs", ["status"])
    op.create_index("ix_agent_runs_created", "agent_runs", ["created_at"])

    # Create agent_approvals table
    op.create_table(
        "agent_approvals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("approval_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("run_id", sa.String(64), nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("tool_name", sa.String(100), nullable=False),
        sa.Column("risk_level", sa.String(16), nullable=False),
        sa.Column("approved_arguments", sa.JSON(), nullable=False),
        sa.Column("argument_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approver_user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("approval_outcome", sa.String(16), server_default="PENDING"),
        sa.Column("used_for_run_id", sa.String(64), nullable=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_approvals_run", "agent_approvals", ["run_id"])
    op.create_index("ix_agent_approvals_tenant", "agent_approvals", ["tenant_id"])
    op.create_index("ix_agent_approvals_expires", "agent_approvals", ["expires_at"])

    # Create agent_actions table
    op.create_table(
        "agent_actions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.String(64), nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("action_type", sa.String(32), nullable=False),
        sa.Column("tool_name", sa.String(100), nullable=True),
        sa.Column("arguments", sa.JSON(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(16), server_default="PENDING"),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_actions_run", "agent_actions", ["run_id"])
    op.create_index("ix_agent_actions_tenant", "agent_actions", ["tenant_id"])
    op.create_index("ix_agent_actions_type", "agent_actions", ["action_type"])

    # Create demo_tickets table
    op.create_table(
        "demo_tickets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticket_id", sa.String(64), unique=True, nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(32), server_default="OPEN"),
        sa.Column("assigned_user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("related_run_id", sa.String(64), nullable=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_demo_tickets_tenant", "demo_tickets", ["tenant_id"])
    op.create_index("ix_demo_tickets_status", "demo_tickets", ["status"])
    op.create_index("ix_demo_tickets_assigned", "demo_tickets", ["assigned_user_id"])


def downgrade() -> None:
    """Run downgrades."""
    op.drop_index("ix_demo_tickets_assigned", table_name="demo_tickets")
    op.drop_index("ix_demo_tickets_status", table_name="demo_tickets")
    op.drop_index("ix_demo_tickets_tenant", table_name="demo_tickets")
    op.drop_table("demo_tickets")
    op.drop_index("ix_agent_actions_type", table_name="agent_actions")
    op.drop_index("ix_agent_actions_tenant", table_name="agent_actions")
    op.drop_index("ix_agent_actions_run", table_name="agent_actions")
    op.drop_table("agent_actions")
    op.drop_index("ix_agent_approvals_expires", table_name="agent_approvals")
    op.drop_index("ix_agent_approvals_tenant", table_name="agent_approvals")
    op.drop_index("ix_agent_approvals_run", table_name="agent_approvals")
    op.drop_table("agent_approvals")
    op.drop_index("ix_agent_runs_created", table_name="agent_runs")
    op.drop_index("ix_agent_runs_status", table_name="agent_runs")
    op.drop_index("ix_agent_runs_tenant", table_name="agent_runs")
    op.drop_table("agent_runs")