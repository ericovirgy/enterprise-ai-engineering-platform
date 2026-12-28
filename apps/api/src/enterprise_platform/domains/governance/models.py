"""Governance domain models.

SQLAlchemy models for the AI Security & Governance Center.

See: apps/api/migrations/versions/20261227_001_governance_models.py
for the additive Alembic migration that creates these tables.
"""


from . import governance  # noqa: F401 imported package module

# ---------------------------------------------------------------------------
# AI Systems
# ---------------------------------------------------------------------------

ai_systems = {
    "__table__": True,  # placeholder; actual table created via migration
}

# ---------------------------------------------------------------------------
# Risks
# ---------------------------------------------------------------------------

risks = {
    "__table__": True,
}

# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------

controls = {
    "__table__": True,
}

# ---------------------------------------------------------------------------
# Evidence
# ---------------------------------------------------------------------------

evidence = {
    "__table__": True,
}

# ---------------------------------------------------------------------------
# EU AI Act Screenings
# ---------------------------------------------------------------------------

ai_act_screenings = {
    "__table__": True,
}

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