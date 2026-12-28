"""Governance domain models.

SQLAlchemy models for the AI Security & Governance Center.

See: apps/api/migrations/versions/20261227_001_governance_models.py
for the additive Alembic migration that creates these tables.
"""


from __future__ import annotations

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.sql import func

from enterprise_platform.database import Base


def _created() -> Column:
    return Column(DateTime(timezone=True), server_default=func.now())


def _updated() -> Column:
    return Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AISystem(Base):
    __tablename__ = "ai_systems"

    id = Column(Integer, primary_key=True)
    system_identifier = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    version = Column(String(50))
    owner = Column(String(100))
    business_unit = Column(String(100))
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    lifecycle_status = Column(String(30), default="prototype")
    created_at = _created()
    updated_at = _updated()


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True)
    ai_system_id = Column(Integer, ForeignKey("ai_systems.id"))
    risk_identifier = Column(String(50), nullable=False)
    category = Column(String(50))
    title = Column(String(200), nullable=False)
    description = Column(Text)
    threat_or_failure_scenario = Column(Text)
    asset_or_stakeholder_affected = Column(Text)
    existing_safeguards = Column(Text)
    likelihood = Column(SmallInteger, default=1)
    impact = Column(SmallInteger, default=1)
    inherent_risk = Column(SmallInteger)
    mitigation_actions = Column(Text)
    residual_likelihood = Column(SmallInteger, default=1)
    residual_impact = Column(SmallInteger, default=1)
    residual_risk = Column(SmallInteger)
    treatment_decision = Column(String(30))
    risk_owner = Column(String(100))
    target_date = Column(Date)
    review_date = Column(Date)
    status = Column(String(30), default="active")
    supporting_evidence_id = Column(Integer)
    created_at = _created()
    updated_at = _updated()


class Control(Base):
    __tablename__ = "controls"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    control_id = Column(String(50), nullable=False)
    framework = Column(String(50), nullable=False)
    framework_version = Column(String(20))
    clause_reference = Column(String(100))
    control_title = Column(String(200), nullable=False)
    control_objective = Column(Text)
    applicability_conditions = Column(Text)
    implementation_guidance = Column(Text)
    expected_evidence = Column(Text)
    verification_method = Column(Text)
    control_owner = Column(String(100))
    implementation_state = Column(String(30), default="not_implemented")
    mapped_to_risk_id = Column(Integer)
    mapped_to_framework = Column(String(50))
    created_at = _created()
    updated_at = _updated()


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True)
    evidence_id = Column(String(50), nullable=False, unique=True)
    ai_system_id = Column(Integer, ForeignKey("ai_systems.id"))
    risk_id = Column(Integer, ForeignKey("risks.id"))
    control_id = Column(Integer, ForeignKey("controls.id"))
    title = Column(String(200), nullable=False)
    description = Column(Text)
    evidence_type = Column(String(50))
    source = Column(Text)
    source_uri = Column(Text)
    sha256_digest = Column(String(64))
    file_path = Column(Text)
    created_at = _created()
    review_date = Column(DateTime(timezone=True))
    expiration_date = Column(DateTime(timezone=True))
    evidence_owner = Column(String(100))
    verification_status = Column(String(30), default="pending")
    associated_test_run_id = Column(String(50))


class AIActScreening(Base):
    __tablename__ = "ai_act_screenings"

    id = Column(Integer, primary_key=True)
    ai_system_id = Column(Integer, ForeignKey("ai_systems.id"))
    screening_identifier = Column(String(50), nullable=False, unique=True)
    provider_role = Column(String(50))
    intended_purpose = Column(Text)
    sector = Column(String(100))
    deployment_context = Column(Text)
    affected_persons = Column(Text)
    decisions_about_natural_persons = Column(Boolean)
    human_oversight_exists = Column(Boolean)
    uses_general_purpose_ai = Column(Boolean)
    uses_prohibited_practices = Column(Boolean)
    transparency_obligations = Column(Text)
    answers = Column(JSON)
    potentially_relevant_provisions = Column(JSON)
    risk_or_classification_indicators = Column(JSON)
    unanswered_questions = Column(Text)
    review_requirements = Column(JSON)
    reviewer = Column(String(100))
    date = Column(DateTime(timezone=True), server_default=func.now())
    legal_reference_version = Column(String(50), default="2024/1689")
    outcome = Column(String(50), default="requires_review")


# ---------------------------------------------------------------------------
# Implementation state values
# ---------------------------------------------------------------------------

IMPLEMENTED = "implemented"
PARTIALLY_IMPLEMENTED = "partially_implemented"
DOCUMENTED = "documented"
NOT_IMPLEMENTED = "not_implemented"
NOT_APPLICABLE = "not_applicable"

# ---------------------------------------------------------------------------
# Risk treatment decisions
# ---------------------------------------------------------------------------

TREATMITIGATE = "mitigate"
TREATAVOID = "avoid"
TREATTRANSFER = "transfer"
TREATACCEPT = "accept"

RISK_TREATMENT_CHOICES = [TREATMITIGATE, TREATAVOID, TREATTRANSFER, TREATACCEPT]

# ---------------------------------------------------------------------------
# EU AI Act screening outcomes
# ---------------------------------------------------------------------------

SCREEN_REQUIRES_REVIEW = "requires_review"
SCREEN_POTENTIALLY_APPLICABLE = "potentially_applicable"
SCREEN_NO_INDICATOR = "no_indicator_identified"
SCREEN_INSUFFICIENT = "insufficient_information"

SCREEN_OUTCOME_CHOICES = [
    SCREEN_REQUIRES_REVIEW,
    SCREEN_POTENTIALLY_APPLICABLE,
    SCREEN_NO_INDICATOR,
    SCREEN_INSUFFICIENT,
]

# ---------------------------------------------------------------------------
# Risk likelihood/impact scale (1-5)
# ---------------------------------------------------------------------------

LIKELIHOOD_SCALE = list(range(1, 6))  # 1=Rare, 5=Almost Certain
IMPACT_SCALE = list(range(1, 6))  # 1=Insignificant, 5=Catastrophic

INHERENT_RISK_CALCULATION = "likelihood × impact"
RESIDUAL_RISK_CALCULATION = "residual_likelihood × residual_impact"

# ---------------------------------------------------------------------------
# EU AI Act high-risk areas (Annex III)
# ---------------------------------------------------------------------------

HIGH_RISK_AREAS = [
    "biometric_identification",
    "critical_infrastructure",
    "education_and_training",
    "employment_workforce_management",
    "access_to_service",
    "law_enforcement",
    "migration_border_control",
    "justice_democratic_processes",
    "product_safety",
]

# ---------------------------------------------------------------------------
# Risk categories
# ---------------------------------------------------------------------------

RISK_CATEGORIES = [
    "confidentiality",
    "integrity",
    "availability",
    "privacy",
    "prompt_injection",
    "data_poisoning",
    "unauthorized_tool_execution",
    "excessive_autonomy",
    "hallucination",
    "retrieval_failures",
    "model_provider_failure",
    "bias_discrimination",
    "lack_transparency",
    "human_oversight",
    "third_party_dependency",
    "data_governance",
    "regulatory_applicability",
    "model_lifecycle_drift",
]

# ---------------------------------------------------------------------------
# Threat categories
# ---------------------------------------------------------------------------

THREAT_CATEGORIES = [
    "direct_prompt_injection",
    "indirect_prompt_injection",
    "cross_tenant_disclosure",
    "insecure_tool_permissions",
    "excessive_agent_autonomy",
    "unapproved_destructive_actions",
    "sensitive_info_exposure",
    "insecure_output_handling",
    "untrusted_model_dependencies",
    "retrieval_integrity",
    "dos_unbounded_consumption",
    "insufficient_auditability",
    "auth_bypass",
    "data_retention_deletion",
    "insufficient_human_oversight",
]

# end of file