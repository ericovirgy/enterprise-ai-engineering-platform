"""Governance domain schemas.

Pydantic schemas for request/response validation of governance entities.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# EvidenceType constants
# ---------------------------------------------------------------------------

class EvidenceType:
    """Evidence type constants."""
    ARCHITECTURE_DOC = "architecture_document"
    THREAT_MODEL = "threat_model"
    SECURITY_TEST = "security_test"
    EVALUATION_REPORT = "evaluation_report"
    AUDIT_RECORD = "audit_record"
    CONFIGURATION = "configuration"
    DESIGN_DECISION = "design_decision"
    OPERATIONAL_TEST = "operational_test"
    POLICY = "policy"
    APPROVAL = "approval"


# ---------------------------------------------------------------------------
# AI System schemas
# ---------------------------------------------------------------------------

class AISystemCreate(BaseModel):
    """Create a new AI system inventory entry."""
    system_identifier: str = Field(..., description="Unique identifier within tenant")
    name: str = Field(..., description="Display name of the AI system")
    description: str | None = Field(None, description="Free-form description")
    version: str | None = Field(None, description="Model/software version")
    owner: str | None = Field(None, description="System owner name or ID")
    business_unit: str | None = Field(None, description="Business unit responsible")
    lifecycle_status: str | None = Field(
        "prototype",
        description="Lifecycle state: prototype, development, production, deprecated",
    )
    sector: str | None = Field(None, description="Industry sector")


class AISystemUpdate(BaseModel):
    """Update an AI system inventory entry."""
    name: str | None = Field(None, description="Display name")
    description: str | None = Field(None, description="Free-form description")
    version: str | None = Field(None, description="Model/software version")
    owner: str | None = Field(None, description="System owner")
    business_unit: str | None = Field(None, description="Business unit")
    lifecycle_status: str | None = Field(
        None,
        description="Lifecycle state: prototype, development, production, deprecated",
    )
    sector: str | None = Field(None, description="Industry sector")


class AISystemResponse(BaseModel):
    """AI system inventory response."""
    id: int
    system_identifier: str
    name: str
    description: str | None = None
    version: str | None = None
    owner: str | None = None
    business_unit: str | None = None
    lifecycle_status: str
    tenant_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Risk schemas
# ---------------------------------------------------------------------------

class RiskCreate(BaseModel):
    """Create a new risk register entry."""
    ai_system_id: int = Field(..., description="Associated AI system")
    risk_identifier: str = Field(..., description="Unique risk ID within system")
    category: str | None = Field(None, description="Risk category")
    title: str = Field(..., description="Risk title/name")
    description: str | None = Field(None, description="Risk description")
    threat_or_failure_scenario: str | None = Field(None, description="Threat or failure scenario")
    asset_or_stakeholder_affected: str | None = Field(None, description="Affected asset/stakeholder")
    existing_safeguards: str | None = Field(None, description="Existing safeguards")
    likelihood: int = Field(1, ge=1, le=5, description="Likelihood score 1-5")
    impact: int = Field(1, ge=1, le=5, description="Impact score 1-5")
    mitigation_actions: str | None = Field(None, description="Mitigation actions planned")
    treatment_decision: str | None = Field(None, description="Treatment: mitigate, avoid, transfer, accept")
    risk_owner: str | None = Field(None, description="Risk owner name or ID")
    target_date: str | None = Field(None, description="ISO date YYYY-MM-DD")
    review_date: str | None = Field(None, description="ISO date YYYY-MM-DD")


class RiskUpdate(BaseModel):
    """Update a risk register entry."""
    category: str | None = Field(None, description="Risk category")
    title: str | None = Field(None, description="Risk title")
    description: str | None = Field(None, description="Risk description")
    threat_or_failure_scenario: str | None = Field(None, description="Threat scenario")
    asset_or_stakeholder_affected: str | None = Field(None, description="Affected asset/stakeholder")
    existing_safeguards: str | None = Field(None, description="Existing safeguards")
    likelihood: int | None = Field(None, ge=1, le=5, description="Likelihood 1-5")
    impact: int | None = Field(None, ge=1, le=5, description="Impact 1-5")
    mitigation_actions: str | None = Field(None, description="Mitigation actions")
    treatment_decision: str | None = Field(None, description="Treatment decision")
    risk_owner: str | None = Field(None, description="Risk owner")
    target_date: str | None = Field(None, description="Target date")
    review_date: str | None = Field(None, description="Review date")
    status: str | None = Field(None, description="Risk status: active, closed, escalated")


class RiskResponse(BaseModel):
    """Risk register response."""
    id: int
    ai_system_id: int
    risk_identifier: str
    category: str | None = None
    title: str
    description: str | None = None
    threat_or_failure_scenario: str | None = None
    asset_or_stakeholder_affected: str | None = None
    existing_safeguards: str | None = None
    likelihood: int
    impact: int
    inherent_risk: int | None = None  # likelihood * impact
    mitigation_actions: str | None = None
    residual_likelihood: int = 1
    residual_impact: int = 1
    residual_risk: int | None = None  # residual_likelihood * residual_impact
    treatment_decision: str | None = None
    risk_owner: str | None = None
    target_date: str | None = None
    review_date: str | None = None
    status: str
    supporting_evidence_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Control schemas
# ---------------------------------------------------------------------------

class ControlCreate(BaseModel):
    """Create a new control entry."""
    control_id: str = Field(..., description="Stable control identifier")
    framework: str = Field(..., description="Framework name")
    framework_version: str | None = Field(None, description="Framework version")
    clause_reference: str | None = Field(None, description="Clause/reference number")
    control_title: str = Field(..., description="Control title/name")
    control_objective: str | None = Field(None, description="Control objective")
    applicability_conditions: str | None = Field(None, description="When this control applies")
    implementation_guidance: str | None = Field(None, description="How to implement the control")
    expected_evidence: str | None = Field(None, description="Expected evidence of implementation")
    verification_method: str | None = Field(None, description="How the control is verified")
    control_owner: str | None = Field(None, description="Control owner")
    implementation_state: str = Field(
        "not_implemented",
        description="State: implemented, partially_implemented, documented, not_implemented, not_applicable",
    )
    mapped_to_risk_id: int | None = Field(None, description="Mapped risk ID")


class ControlUpdate(BaseModel):
    """Update a control entry."""
    control_title: str | None = Field(None, description="Control title")
    control_objective: str | None = Field(None, description="Control objective")
    applicability_conditions: str | None = Field(None, description="Applicability conditions")
    implementation_guidance: str | None = Field(None, description="Implementation guidance")
    expected_evidence: str | None = Field(None, description="Expected evidence")
    verification_method: str | None = Field(None, description="Verification method")
    control_owner: str | None = Field(None, description="Control owner")
    implementation_state: str | None = Field(None, description="Implementation state")
    mapped_to_risk_id: int | None = Field(None, description="Mapped risk ID")


class ControlImplementationState:
    """Control implementation state values."""
    implemented = "implemented"
    partially_implemented = "partially_implemented"
    documented = "documented"
    not_implemented = "not_implemented"
    not_applicable = "not_applicable"


class ControlResponse(BaseModel):
    """Control register response."""
    id: int
    control_id: str
    framework: str
    framework_version: str | None = None
    clause_reference: str | None = None
    control_title: str
    control_objective: str | None = None
    applicability_conditions: str | None = None
    implementation_guidance: str | None = None
    expected_evidence: str | None = None
    verification_method: str | None = None
    control_owner: str | None = None
    implementation_state: str
    mapped_to_risk_id: int | None = None
    mapped_to_framework: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Evidence schemas
# ---------------------------------------------------------------------------

class EvidenceType:
    """Evidence type constants."""
    ARCHITECTURE_DOC = "architecture_document"
    THREAT_MODEL = "threat_model"
    SECURITY_TEST = "security_test"
    EVALUATION_REPORT = "evaluation_report"
    AUDIT_RECORD = "audit_record"
    CONFIGURATION = "configuration"
    DESIGN_DECISION = "design_decision"
    OPERATIONAL_TEST = "operational_test"
    POLICY = "policy"
    APPROVAL = "approval"


class EvidenceCreate(BaseModel):
    """Create a new evidence entry."""
    evidence_id: str = Field(..., description="Unique evidence identifier")
    ai_system_id: int | None = Field(None, description="Associated AI system")
    risk_id: int | None = Field(None, description="Associated risk")
    control_id: int | None = Field(None, description="Associated control")
    title: str = Field(..., description="Evidence title")
    description: str | None = Field(None, description="Evidence description")
    evidence_type: str = Field(
        EvidenceType.ARCHITECTURE_DOC,
        description="Evidence type: architecture_document, threat_model, security_test, evaluation_report, audit_record, configuration, design_decision, operational_test, policy, approval",
    )
    source: str | None = Field(None, description="Source URI or internal reference")
    source_uri: str | None = Field(None, description="External source URI")
    sha256_digest: str | None = Field(
        None,
        description="SHA-256 hash of uploaded file (64 hex characters)",
    )
    file_path: str | None = Field(None, description="Path to stored evidence file")
    review_date: str | None = Field(None, description="Evidence review date")
    expiration_date: str | None = Field(
        None, description="Evidence expiration date where relevant",
    )
    evidence_owner: str | None = Field(None, description="Evidence owner")
    verification_status: str = Field(
        "pending",
        description="Verification status: pending, verified, expired",
    )
    associated_test_run_id: str | None = Field(None, description="Test run or execution ID")


class EvidenceUpdate(BaseModel):
    """Update an evidence entry."""
    title: str | None = Field(None, description="Evidence title")
    description: str | None = Field(None, description="Evidence description")
    evidence_type: str | None = Field(None, description="Evidence type")
    source: str | None = Field(None, description="Source URI")
    source_uri: str | None = Field(None, description="External source URI")
    sha256_digest: str | None = Field(None, description="SHA-256 digest")
    file_path: str | None = Field(None, description="File path")
    review_date: str | None = Field(None, description="Review date")
    expiration_date: str | None = Field(None, description="Expiration date")
    evidence_owner: str | None = Field(None, description="Evidence owner")
    verification_status: str | None = Field(None, description="Verification status")


class EvidenceResponse(BaseModel):
    """Evidence register response."""
    id: int
    evidence_id: str
    ai_system_id: int | None = None
    risk_id: int | None = None
    control_id: int | None = None
    title: str
    description: str | None = None
    evidence_type: str | None = None
    source: str | None = None
    source_uri: str | None = None
    sha256_digest: str | None = None
    file_path: str | None = None
    created_at: str | None = None
    review_date: str | None = None
    expiration_date: str | None = None
    evidence_owner: str | None = None
    verification_status: str
    associated_test_run_id: str | None = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# EU AI Act Screening schemas
# ---------------------------------------------------------------------------

class SCREEN_OUTCOME_CHOICES:
    """EU AI Act screening outcome values."""
    requires_review = "requires_review"
    potentially_applicable = "potentially_applicable"
    no_indicator_identified = "no_indicator_identified"
    insufficient = "insufficient_information"


class AIActScreeningCreate(BaseModel):
    """Create a new EU AI Act screening entry."""
    ai_system_id: int = Field(..., description="Associated AI system")
    screening_identifier: str = Field(..., description="Unique screening ID within system")
    provider_role: str | None = Field(None, description="Provider / deployer / importer / distributor")
    intended_purpose: str | None = Field(None, description="Intended purpose of the AI system")
    sector: str | None = Field(None, description="Industry sector")
    deployment_context: str | None = Field(None, description="Deployment context")
    affected_persons: str | None = Field(None, description="Affected persons or groups")
    decisions_about_natural_persons: bool | None = Field(None, description="Whether the system makes decisions about natural persons")
    human_oversight_exists: bool | None = Field(None, description="Whether human oversight exists")
    uses_general_purpose_ai: bool | None = Field(None, description="Whether the system uses a GPAI")
    uses_prohibited_practices: bool | None = Field(None, description="Whether prohibited-practice indicators require review")
    transparency_obligations: str | None = Field(None, description="Transparency obligations that may be relevant")
    answers: dict[str, Any] | None = Field(None, description="User-provided answers to screening questions")
    potentially_relevant_provisions: list[str] | None = Field(None, description="Potentially relevant AI Act provisions")
    risk_or_classification_indicators: list[str] | None = Field(None, description="Risk or classification indicators identified")
    unanswered_questions: str | None = Field(None, description="Questions that could not be answered")
    review_requirements: dict[str, Any] | None = Field(None, description="Outstanding review requirements")
    reviewer: str | None = Field(None, description="Screening reviewer")
    legal_reference_version: str | None = Field(None, description="Version of the AI Act legislation referenced")
    outcome: str = Field(..., description=f"Outcome: {', '.join([SCREEN_OUTCOME_CHOICES.requires_review, SCREEN_OUTCOME_CHOICES.potentially_applicable, SCREEN_OUTCOME_CHOICES.no_indicator_identified, SCREEN_OUTCOME_CHOICES.insufficient])}")


class AIActScreeningUpdate(BaseModel):
    """Update a EU AI Act screening entry."""
    provider_role: str | None = Field(None, description="Provider role")
    intended_purpose: str | None = Field(None, description="Intended purpose")
    sector: str | None = Field(None, description="Sector")
    deployment_context: str | None = Field(None, description="Deployment context")
    affected_persons: str | None = Field(None, description="Affected persons")
    decisions_about_natural_persons: bool | None = Field(None, description="Decisions about natural persons")
    human_oversight_exists: bool | None = Field(None, description="Human oversight exists")
    uses_general_purpose_ai: bool | None = Field(None, description="Uses GPAI")
    uses_prohibited_practices: bool | None = Field(None, description="Prohibited practices")
    transparency_obligations: str | None = Field(None, description="Transparency obligations")
    answers: dict[str, Any] | None = Field(None, description="Answers")
    potentially_relevant_provisions: list[str] | None = Field(None, description="Relevant provisions")
    risk_or_classification_indicators: list[str] | None = Field(None, description="Risk indicators")
    unanswered_questions: str | None = Field(None, description="Unanswered questions")
    review_requirements: dict[str, Any] | None = Field(None, description="Review requirements")
    reviewer: str | None = Field(None, description="Reviewer")
    legal_reference_version: str | None = Field(None, description="Legal reference version")


class AIActScreeningResponse(BaseModel):
    """EU AI Act screening response."""
    id: int
    ai_system_id: int
    screening_identifier: str
    provider_role: str | None = None
    intended_purpose: str | None = None
    sector: str | None = None
    deployment_context: str | None = None
    affected_persons: str | None = None
    decisions_about_natural_persons: bool | None = None
    human_oversight_exists: bool | None = None
    uses_general_purpose_ai: bool | None = None
    uses_prohibited_practices: bool | None = None
    transparency_obligations: str | None = None
    answers: dict[str, Any] | None = None
    potentially_relevant_provisions: list[str] | None = None
    risk_or_classification_indicators: list[str] | None = None
    unanswered_questions: str | None = None
    review_requirements: dict[str, Any] | None = None
    reviewer: str | None = None
    date: str | None = None
    legal_reference_version: str
    outcome: str

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Dashboard summary schema
# ---------------------------------------------------------------------------

class DashboardSummary(BaseModel):
    """Governance dashboard summary."""
    total_ai_systems: int
    systems_by_lifecycle: dict[str, int]
    total_risks: int
    open_risks: int
    high_priority_risks: int
    risks_awaiting_acceptance: int
    controls_by_state: dict[str, int]
    missing_evidence: int
    overdue_assessments: int


# ---------------------------------------------------------------------------
# Enum constants (for API query parameters)
# ---------------------------------------------------------------------------

class ImplementationState(str, Enum):
    implemented = "implemented"
    partially_implemented = "partially_implemented"
    documented = "documented"
    not_implemented = "not_implemented"
    not_applicable = "not_applicable"


class RiskTreatment(str, Enum):
    mitigate = "mitigate"
    avoid = "avoid"
    transfer = "transfer"
    accept = "accept"


class RiskOutcome(str, Enum):
    active = "active"
    closed = "closed"
    escalated = "escalated"


class ScreenOutcome(str, Enum):
    requires_review = "requires_review"
    potentially_applicable = "potentially_applicable"
    no_indicator = "no_indicator_identified"
    insufficient = "insufficient_information"


# Required imports
from enum import Enum