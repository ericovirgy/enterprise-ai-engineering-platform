"""Initial governance models.

Revision ID: 20261227_001
Revises: 20261226_004
Create Date: 2026-12-27 14:00:00.000000

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
from sqlalchemy import func

# revision identifiers, used by Alembic.
revision = "20261227_001"
down_revision = "20261226_004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create governance tables."""
    # ─── ai_systems ────────────────────────────────────────────
    op.create_table(
        "ai_systems",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("system_identifier", sa.String(100), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("version", sa.String(50), nullable=True),
        sa.Column("owner", sa.String(100), nullable=True),
        sa.Column("business_unit", sa.String(100), nullable=True),
        sa.Column("tenant_id", sa.Integer(), sa.ForeignKey("tenants.id"), nullable=True),
        sa.Column("lifecycle_status", sa.String(30), nullable=True,
                  server_default="prototype"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True),
                  nullable_onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("system_identifier", "tenant_id",
                           name="uix_system_tenant"),
    )
    op.create_index("ix_ai_systems_tenant_id", "ai_systems", ["tenant_id"])

    # ─── risks ─────────────────────────────────────────────────
    op.create_table(
        "risks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ai_system_id", sa.Integer(),
                  sa.ForeignKey("ai_systems.id"), nullable=True),
        sa.Column("risk_identifier", sa.String(50), nullable=False),
        sa.Column("category", sa.String(50), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("threat_or_failure_scenario", sa.Text(), nullable=True),
        sa.Column("asset_or_stakeholder_affected", sa.Text(), nullable=True),
        sa.Column("existing_safeguards", sa.Text(), nullable=True),
        sa.Column("likelihood", sa.SmallInteger(), nullable=True,
                  server_default="1"),
        sa.Column("impact", sa.SmallInteger(), nullable=True,
                  server_default="1"),
        sa.Column("inherent_risk", sa.SmallInteger(), nullable=True),
        # inherent_risk = likelihood × impact (computed in application or DB trigger)
        sa.Column("mitigation_actions", sa.Text(), nullable=True),
        sa.Column("residual_likelihood", sa.SmallInteger(), nullable=True,
                  server_default="1"),
        sa.Column("residual_impact", sa.SmallInteger(), nullable=True,
                  server_default="1"),
        sa.Column("residual_risk", sa.SmallInteger(), nullable=True),
        # residual_risk = residual_likelihood × residual_impact
        sa.Column("treatment_decision", sa.String(30), nullable=True),
        sa.Column("risk_owner", sa.String(100), nullable=True),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("review_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(30), nullable=True,
                  server_default="active"),
        sa.Column("supporting_evidence_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True),
                  nullable_onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ai_system_id", "risk_identifier",
                           name="uix_system_risk"),
        sa.Index("ix_risks_ai_system_id", "ai_system_id"),
    )

    # ─── controls ──────────────────────────────────────────────
    op.create_table(
        "controls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("control_id", sa.String(50), nullable=False),
        sa.Column("framework", sa.String(50), nullable=False),
        sa.Column("framework_version", sa.String(20), nullable=True),
        sa.Column("clause_reference", sa.String(100), nullable=True),
        sa.Column("control_title", sa.String(200), nullable=False),
        sa.Column("control_objective", sa.Text(), nullable=True),
        sa.Column("applicability_conditions", sa.Text(), nullable=True),
        sa.Column("implementation_guidance", sa.Text(), nullable=True),
        sa.Column("expected_evidence", sa.Text(), nullable=True),
        sa.Column("verification_method", sa.Text(), nullable=True),
        sa.Column("control_owner", sa.String(100), nullable=True),
        sa.Column("implementation_state", sa.String(30), nullable=True,
                  server_default="not_implemented"),
        sa.Column("mapped_to_risk_id", sa.Integer(), nullable=True),
        sa.Column("mapped_to_framework", sa.String(50), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True),
                  nullable_onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("control_id", "framework",
                           name="uix_control_framework"),
        sa.Index("ix_controls_framework", "framework"),
        sa.Index("ix_controls_owner", "control_owner"),
    )

    # ─── evidence ──────────────────────────────────────────────
    op.create_table(
        "evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evidence_id", sa.String(50), nullable=False),
        sa.Column("ai_system_id", sa.Integer(),
                  sa.ForeignKey("ai_systems.id"), nullable=True),
        sa.Column("risk_id", sa.Integer(), sa.ForeignKey("risks.id"), nullable=True),
        sa.Column("control_id", sa.Integer(), sa.ForeignKey("controls.id"), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("evidence_type", sa.String(50), nullable=True),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("source_uri", sa.Text(), nullable=True),
        sa.Column("sha256_digest", sa.String(64), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("review_date", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("expiration_date", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("evidence_owner", sa.String(100), nullable=True),
        sa.Column("verification_status", sa.String(30), nullable=True,
                  server_default="pending"),
        sa.Column("associated_test_run_id", sa.String(50), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("evidence_id", name="uix_evidence_id"),
        sa.Index("ix_evidence_ai_system_id", "ai_system_id"),
        sa.Index("ix_evidence_risk_id", "risk_id"),
        sa.Index("ix_evidence_control_id", "control_id"),
    )

    # ─── ai_act_screenings ─────────────────────────────────────
    op.create_table(
        "ai_act_screenings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ai_system_id", sa.Integer(),
                  sa.ForeignKey("ai_systems.id"), nullable=True),
        sa.Column("screening_identifier", sa.String(50), nullable=False),
        sa.Column("provider_role", sa.String(50), nullable=True),
        sa.Column("intended_purpose", sa.Text(), nullable=True),
        sa.Column("sector", sa.String(100), nullable=True),
        sa.Column("deployment_context", sa.Text(), nullable=True),
        sa.Column("affected_persons", sa.Text(), nullable=True),
        sa.Column("decisions_about_natural_persons", sa.Boolean(), nullable=True),
        sa.Column("human_oversight_exists", sa.Boolean(), nullable=True),
        sa.Column("uses_general_purpose_ai", sa.Boolean(), nullable=True),
        sa.Column("uses_prohibited_practices", sa.Boolean(), nullable=True),
        sa.Column("transparency_obligations", sa.Text(), nullable=True),
        sa.Column("answers", postgresql.JSONB(), nullable=True),
        sa.Column("potentially_relevant_provisions", postgresql.JSONB(), nullable=True),
        sa.Column("risk_or_classification_indicators", postgresql.JSONB(), nullable=True),
        sa.Column("unanswered_questions", sa.Text(), nullable=True),
        sa.Column("review_requirements", postgresql.JSONB(), nullable=True),
        sa.Column("reviewer", sa.String(100), nullable=True),
        sa.Column("date", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("legal_reference_version", sa.String(50), nullable=True),
        sa.Column("outcome", sa.String(50), nullable=True),  # REQUIRES_REVIEW etc.
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("screening_identifier", name="uix_screening_identifier"),
        sa.Index("ix_ai_act_screenings_ai_system_id", "ai_system_id"),
    )

    # ─── Indexes ───────────────────────────────────────────────
    op.create_index("ix_ai_systems_tenant_id", "ai_systems", ["tenant_id"])
    op.create_index("ix_risks_ai_system_id", "risks", ["ai_system_id"])
    op.create_index("ix_controls_framework", "controls", ["framework"])
    op.create_index("ix_evidence_ai_system_id", "evidence", ["ai_system_id"])
    op.create_index("ix_evidence_risk_id", "evidence", ["risk_id"])
    op.create_index("ix_evidence_control_id", "evidence", ["control_id"])


def downgrade() -> None:
    """Remove governance tables (additive only, preserves existing data)."""
    op.drop_table("ai_act_screenings")
    op.drop_table("evidence")
    op.drop_table("controls")
    op.drop_table("risks")
    op.drop_table("ai_systems")