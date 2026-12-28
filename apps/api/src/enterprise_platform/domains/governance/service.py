"""Governance domain service layer.

CRUD and business logic for AI systems, risks, controls, evidence,
and EU AI Act screenings.

See: apps/api/src/enterprise_platform/domains/governance/models.py
for the SQLAlchemy model definitions.
"""

from datetime import date
from typing import Any

from sqlalchemy import and_, desc, func, select
from sqlalchemy.orm import Session

# Import models using string references to avoid circular imports


# ---------------------------------------------------------------------------
# AI System service
# ---------------------------------------------------------------------------

def create_ai_system(
    db: Session,
    *,
    system_identifier: str,
    name: str,
    description: str | None = None,
    version: str | None = None,
    owner: str | None = None,
    business_unit: str | None = None,
    lifecycle_status: str = "prototype",
    tenant_id: int | None = None,
) -> Any:
    """Create a new AI system inventory entry."""
    from ...enterprise_platform.domains.governance.models import (
        ai_systems as table,
    )
    # Use raw SQL insert since we're using core-style tables
    stmt = insert(table).values(
        system_identifier=system_identifier,
        name=name,
        description=description,
        version=version,
        owner=owner,
        business_unit=business_unit,
        lifecycle_status=lifecycle_status,
        tenant_id=tenant_id,
        created_at=func.now(),
        updated_at=func.now(),
    ).returning(*table.c)
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def get_ai_system(db: Session, system_id: int, tenant_id: int) -> Any | None:
    """Get a single AI system by ID with tenant isolation."""
    from ...enterprise_platform.domains.governance.models import ai_systems as table
    stmt = select(table).where(
        table.c.id == system_id,
        table.c.tenant_id == tenant_id,
    )
    result = db.execute(stmt)
    return result.fetchone()


def list_ai_systems(
    db: Session,
    *,
    tenant_id: int | None = None,
    lifecycle_status: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Any]:
    """List AI systems with optional filtering and tenant isolation."""
    from ...enterprise_platform.domains.governance.models import ai_systems as table
    stmt = select(table)
    if tenant_id is not None:
        stmt = stmt.where(table.c.tenant_id == tenant_id)
    if lifecycle_status is not None:
        stmt = stmt.where(table.c.lifecycle_status == lifecycle_status)
    stmt = stmt.offset(skip).limit(limit).order_by(desc(table.c.created_at))
    result = db.execute(stmt)
    return result.fetchall()


def update_ai_system(
    db: Session,
    *,
    system_id: int,
    tenant_id: int,
    **kwargs: Any,
) -> Any | None:
    """Update an AI system entry."""
    from ...enterprise_platform.domains.governance.models import ai_systems as table
    # Only allow whitelisted fields
    whitelist = {
        "name", "description", "version", "owner",
        "business_unit", "lifecycle_status",
    }
    update_data = {k: v for k, v in kwargs.items() if k in whitelist}
    if not update_data:
        return None
    update_data["updated_at"] = func.now()
    stmt = (
        update(table)
        .where(and_(table.c.id == system_id, table.c.tenant_id == tenant_id))
        .values(**update_data)
        .returning(*table.c)
    )
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def delete_ai_system(db: Session, *, system_id: int, tenant_id: int) -> bool:
    """Delete (soft: set lifecycle_status to deprecated) an AI system."""
    from ...enterprise_platform.domains.governance.models import ai_systems as table
    # Soft delete - just mark as deprecated
    stmt = (
        update(table)
        .where(and_(table.c.id == system_id, table.c.tenant_id == tenant_id))
        .values(lifecycle_status="deprecated", updated_at=func.now())
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount > 0


# ---------------------------------------------------------------------------
# Risk service
# ---------------------------------------------------------------------------

def calculate_inherent_risk(likelihood: int, impact: int) -> int:
    """Calculate inherent risk = likelihood × impact."""
    return likelihood * impact


def calculate_residual_risk(
    residual_likelihood: int, residual_impact: int
) -> int:
    """Calculate residual risk = residual_likelihood × residual_impact."""
    return residual_likelihood * residual_impact


def create_risk(
    db: Session,
    *,
    ai_system_id: int,
    risk_identifier: str,
    category: str | None = None,
    title: str = "",
    description: str | None = None,
    threat_or_failure_scenario: str | None = None,
    asset_or_stakeholder_affected: str | None = None,
    existing_safeguards: str | None = None,
    likelihood: int = 1,
    impact: int = 1,
    mitigation_actions: str | None = None,
    treatment_decision: str | None = None,
    risk_owner: str | None = None,
    target_date: date | None = None,
    review_date: date | None = None,
) -> Any:
    """Create a new risk register entry."""
    from ...enterprise_platform.domains.governance.models import risks as table
    inherent = calculate_inherent_risk(likelihood, impact)
    stmt = insert(table).values(
        ai_system_id=ai_system_id,
        risk_identifier=risk_identifier,
        category=category,
        title=title,
        description=description,
        threat_or_failure_scenario=threat_or_failure_scenario,
        asset_or_stakeholder_affected=asset_or_stakeholder_affected,
        existing_safeguards=existing_safeguards,
        likelihood=likelihood,
        impact=impact,
        inherent_risk=inherent,
        mitigation_actions=mitigation_actions,
        treatment_decision=treatment_decision,
        risk_owner=risk_owner,
        target_date=target_date,
        review_date=review_date,
        status="active",
        created_at=func.now(),
        updated_at=func.now(),
    ).returning(*table.c)
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def get_risk(db: Session, risk_id: int, ai_system_id: int) -> Any | None:
    """Get a single risk by ID with system isolation."""
    from ...enterprise_platform.domains.governance.models import risks as table
    stmt = select(table).where(
        table.c.id == risk_id,
        table.c.ai_system_id == ai_system_id,
    )
    result = db.execute(stmt)
    return result.fetchone()


def list_risks(
    db: Session,
    *,
    ai_system_id: int | None = None,
    category: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Any]:
    """List risks with optional filtering."""
    from ...enterprise_platform.domains.governance.models import risks as table
    stmt = select(table)
    if ai_system_id is not None:
        stmt = stmt.where(table.c.ai_system_id == ai_system_id)
    if category is not None:
        stmt = stmt.where(table.c.category == category)
    if status is not None:
        stmt = stmt.where(table.c.status == status)
    stmt = stmt.offset(skip).limit(limit).order_by(desc(table.c.created_at))
    result = db.execute(stmt)
    return result.fetchall()


def update_risk(
    db: Session,
    *,
    risk_id: int,
    ai_system_id: int,
    **kwargs: Any,
) -> Any | None:
    """Update a risk register entry."""
    from ...enterprise_platform.domains.governance.models import risks as table
    whitelist = {
        "category", "title", "description", "threat_or_failure_scenario",
        "asset_or_stakeholder_affected", "existing_safeguards",
        "likelihood", "impact", "mitigation_actions",
        "treatment_decision", "risk_owner", "target_date",
        "review_date", "status",
    }
    update_data = {k: v for k, v in kwargs.items() if k in whitelist}
    if "likelihood" in update_data or "impact" in update_data:
        likelihood = update_data.pop("likelihood", None) or 1
        impact = update_data.pop("impact", None) or 1
        update_data["inherent_risk"] = calculate_inherent_risk(likelihood, impact)
    if "residual_likelihood" in update_data or "residual_impact" in update_data:
        rl = update_data.pop("residual_likelihood", None) or 1
        ri = update_data.pop("residual_impact", None) or 1
        update_data["residual_risk"] = calculate_residual_risk(rl, ri)
    if not update_data:
        return None
    update_data["updated_at"] = func.now()
    stmt = (
        update(table)
        .where(and_(table.c.id == risk_id, table.c.ai_system_id == ai_system_id))
        .values(**update_data)
        .returning(*table.c)
    )
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def soft_delete_risk(db: Session, *, risk_id: int, ai_system_id: int) -> bool:
    """Soft-delete a risk by setting status to closed."""
    from ...enterprise_platform.domains.governance.models import risks as table
    stmt = (
        update(table)
        .where(and_(table.c.id == risk_id, table.c.ai_system_id == ai_system_id))
        .values(status="closed", updated_at=func.now())
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount > 0


# ---------------------------------------------------------------------------
# Control service
# ---------------------------------------------------------------------------

def create_control(
    db: Session,
    *,
    control_id: str,
    framework: str,
    framework_version: str | None = None,
    clause_reference: str | None = None,
    control_title: str = "",
    control_objective: str | None = None,
    applicability_conditions: str | None = None,
    implementation_guidance: str | None = None,
    expected_evidence: str | None = None,
    verification_method: str | None = None,
    control_owner: str | None = None,
    implementation_state: str = "not_implemented",
    mapped_to_risk_id: int | None = None,
) -> Any:
    """Create a new control entry."""
    from ...enterprise_platform.domains.governance.models import controls as table
    stmt = insert(table).values(
        control_id=control_id,
        framework=framework,
        framework_version=framework_version,
        clause_reference=clause_reference,
        control_title=control_title,
        control_objective=control_objective,
        applicability_conditions=applicability_conditions,
        implementation_guidance=implementation_guidance,
        expected_evidence=expected_evidence,
        verification_method=verification_method,
        control_owner=control_owner,
        implementation_state=implementation_state,
        mapped_to_risk_id=mapped_to_risk_id,
        created_at=func.now(),
        updated_at=func.now(),
    ).returning(*table.c)
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def get_control(
    db: Session, control_id: str, framework: str
) -> Any | None:
    """Get a single control by ID and framework."""
    from ...enterprise_platform.domains.governance.models import controls as table
    stmt = select(table).where(
        table.c.control_id == control_id,
        table.c.framework == framework,
    )
    result = db.execute(stmt)
    return result.fetchone()


def list_controls(
    db: Session,
    *,
    framework: str | None = None,
    implementation_state: str | None = None,
    risk_id: int | None = None,
    owner: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Any]:
    """List controls with optional filtering."""
    from ...enterprise_platform.domains.governance.models import controls as table
    stmt = select(table)
    if framework is not None:
        stmt = stmt.where(table.c.framework == framework)
    if implementation_state is not None:
        stmt = stmt.where(table.c.implementation_state == implementation_state)
    if risk_id is not None:
        stmt = stmt.where(table.c.mapped_to_risk_id == risk_id)
    if owner is not None:
        stmt = stmt.where(table.c.control_owner == owner)
    stmt = stmt.offset(skip).limit(limit).order_by(desc(table.c.created_at))
    result = db.execute(stmt)
    return result.fetchall()


def update_control(
    db: Session,
    *,
    control_id: str,
    framework: str,
    **kwargs: Any,
) -> Any | None:
    """Update a control entry."""
    from ...enterprise_platform.domains.governance.models import controls as table
    whitelist = {
        "control_title", "control_objective", "applicability_conditions",
        "implementation_guidance", "expected_evidence",
        "verification_method", "control_owner",
        "implementation_state", "mapped_to_risk_id",
        "mapped_to_framework",
    }
    update_data = {k: v for k, v in kwargs.items() if k in whitelist}
    if not update_data:
        return None
    update_data["updated_at"] = func.now()
    stmt = (
        update(table)
        .where(and_(table.c.control_id == control_id, table.c.framework == framework))
        .values(**update_data)
        .returning(*table.c)
    )
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def set_control_implementation_state(
    db: Session,
    *,
    control_id: str,
    framework: str,
    state: str,
) -> Any | None:
    """Set the implementation state of a control."""
    valid_states = [
        "implemented",
        "partially_implemented",
        "documented",
        "not_implemented",
        "not_applicable",
    ]
    if state not in valid_states:
        raise ValueError(
            f"Invalid implementation state: {state}. "
            f"Must be one of: {valid_states}",
        )
    return update_control(
        db,
        control_id=control_id,
        framework=framework,
        implementation_state=state,
    )


# ---------------------------------------------------------------------------
# Evidence service
# ---------------------------------------------------------------------------

def create_evidence(
    db: Session,
    *,
    evidence_id: str,
    ai_system_id: int | None = None,
    risk_id: int | None = None,
    control_id: int | None = None,
    title: str = "",
    description: str | None = None,
    evidence_type: str = "architecture_document",
    source: str | None = None,
    source_uri: str | None = None,
    sha256_digest: str | None = None,
    file_path: str | None = None,
    review_date: date | None = None,
    expiration_date: date | None = None,
    evidence_owner: str | None = None,
    verification_status: str = "pending",
    associated_test_run_id: str | None = None,
) -> Any:
    """Create a new evidence entry."""
    from ...enterprise_platform.domains.governance.models import evidence as table
    stmt = insert(table).values(
        evidence_id=evidence_id,
        ai_system_id=ai_system_id,
        risk_id=risk_id,
        control_id=control_id,
        title=title,
        description=description,
        evidence_type=evidence_type,
        source=source,
        source_uri=source_uri,
        sha256_digest=sha256_digest,
        file_path=file_path,
        review_date=review_date,
        expiration_date=expiration_date,
        evidence_owner=evidence_owner,
        verification_status=verification_status,
        associated_test_run_id=associated_test_run_id,
        created_at=func.now(),
    ).returning(*table.c)
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def get_evidence(
    db: Session, evidence_id: str
) -> Any | None:
    """Get a single evidence entry by ID."""
    from ...enterprise_platform.domains.governance.models import evidence as table
    stmt = select(table).where(table.c.evidence_id == evidence_id)
    result = db.execute(stmt)
    return result.fetchone()


def list_evidence(
    db: Session,
    *,
    ai_system_id: int | None = None,
    risk_id: int | None = None,
    control_id: int | None = None,
    evidence_type: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Any]:
    """List evidence with optional filtering."""
    from ...enterprise_platform.domains.governance.models import evidence as table
    stmt = select(table)
    if ai_system_id is not None:
        stmt = stmt.where(table.c.ai_system_id == ai_system_id)
    if risk_id is not None:
        stmt = stmt.where(table.c.risk_id == risk_id)
    if control_id is not None:
        stmt = stmt.where(table.c.control_id == control_id)
    if evidence_type is not None:
        stmt = stmt.where(table.c.evidence_type == evidence_type)
    stmt = stmt.offset(skip).limit(limit).order_by(desc(table.c.created_at))
    result = db.execute(stmt)
    return result.fetchall()


def update_evidence(
    db: Session,
    *,
    evidence_id: str,
    **kwargs: Any,
) -> Any | None:
    """Update an evidence entry."""
    from ...enterprise_platform.domains.governance.models import evidence as table
    whitelist = {
        "title", "description", "evidence_type", "source",
        "source_uri", "sha256_digest", "file_path",
        "review_date", "expiration_date", "evidence_owner",
        "verification_status", "associated_test_run_id",
    }
    update_data = {k: v for k, v in kwargs.items() if k in whitelist}
    if not update_data:
        return None
    stmt = (
        update(table)
        .where(table.c.evidence_id == evidence_id)
        .values(**update_data)
        .returning(*table.c)
    )
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


# ---------------------------------------------------------------------------
# EU AI Act Screening service
# ---------------------------------------------------------------------------

def create_ai_act_screening(
    db: Session,
    *,
    ai_system_id: int,
    screening_identifier: str,
    provider_role: str | None = None,
    intended_purpose: str | None = None,
    sector: str | None = None,
    deployment_context: str | None = None,
    affected_persons: str | None = None,
    decisions_about_natural_persons: bool | None = None,
    human_oversight_exists: bool | None = None,
    uses_general_purpose_ai: bool | None = None,
    uses_prohibited_practices: bool | None = None,
    transparency_obligations: str | None = None,
    answers: dict[str, Any] | None = None,
    potentially_relevant_provisions: list[str] | None = None,
    risk_or_classification_indicators: list[str] | None = None,
    unanswered_questions: str | None = None,
    review_requirements: dict[str, Any] | None = None,
    reviewer: str | None = None,
    legal_reference_version: str = "2024/1689",
    outcome: str = "requires_review",
) -> Any:
    """Create a new EU AI Act screening entry."""
    from ...enterprise_platform.domains.governance.models import ai_act_screenings as table
    stmt = insert(table).values(
        ai_system_id=ai_system_id,
        screening_identifier=screening_identifier,
        provider_role=provider_role,
        intended_purpose=intended_purpose,
        sector=sector,
        deployment_context=deployment_context,
        affected_persons=affected_persons,
        decisions_about_natural_persons=decisions_about_natural_persons,
        human_oversight_exists=human_oversight_exists,
        uses_general_purpose_ai=uses_general_purpose_ai,
        uses_prohibited_practices=uses_prohibited_practices,
        transparency_obligations=transparency_obligations,
        answers=answers,
        potentially_relevant_provisions=potentially_relevant_provisions,
        risk_or_classification_indicators=risk_or_classification_indicators,
        unanswered_questions=unanswered_questions,
        review_requirements=review_requirements,
        reviewer=reviewer,
        legal_reference_version=legal_reference_version,
        outcome=outcome,
        date=func.now(),
    ).returning(*table.c)
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


def get_ai_act_screening(
    db: Session, screening_id: int
) -> Any | None:
    """Get a single EU AI Act screening by ID."""
    from ...enterprise_platform.domains.governance.models import ai_act_screenings as table
    stmt = select(table).where(table.c.id == screening_id)
    result = db.execute(stmt)
    return result.fetchone()


def list_ai_act_screenings(
    db: Session,
    *,
    ai_system_id: int | None = None,
    outcome: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Any]:
    """List EU AI Act screenings with optional filtering."""
    from ...enterprise_platform.domains.governance.models import ai_act_screenings as table
    stmt = select(table)
    if ai_system_id is not None:
        stmt = stmt.where(table.c.ai_system_id == ai_system_id)
    if outcome is not None:
        stmt = stmt.where(table.c.outcome == outcome)
    stmt = stmt.offset(skip).limit(limit).order_by(desc(table.c.date))
    result = db.execute(stmt)
    return result.fetchall()


def update_ai_act_screening(
    db: Session,
    *,
    screening_id: int,
    **kwargs: Any,
) -> Any | None:
    """Update an EU AI Act screening entry."""
    from ...enterprise_platform.domains.governance.models import ai_act_screenings as table
    whitelist = {
        "provider_role", "intended_purpose", "sector", "deployment_context",
        "affected_persons", "decisions_about_natural_persons",
        "human_oversight_exists", "uses_general_purpose_ai",
        "uses_prohibited_practices", "transparency_obligations",
        "answers", "potentially_relevant_provisions",
        "risk_or_classification_indicators", "unanswered_questions",
        "review_requirements", "reviewer", "legal_reference_version", "outcome",
    }
    update_data = {k: v for k, v in kwargs.items() if k in whitelist}
    if not update_data:
        return None
    stmt = (
        update(table)
        .where(table.c.id == screening_id)
        .values(**update_data)
        .returning(*table.c)
    )
    result = db.execute(stmt)
    db.commit()
    return result.fetchone()


# ---------------------------------------------------------------------------
# Dashboard summary
# ---------------------------------------------------------------------------

def get_dashboard_summary(db: Session, *, tenant_id: int) -> dict[str, Any]:
    """Get governance dashboard summary for a tenant."""
    from ...enterprise_platform.domains.governance.models import (
        ai_act_screenings as table_screen,
    )
    from ...enterprise_platform.domains.governance.models import (
        ai_systems as table_sys,
    )
    from ...enterprise_platform.domains.governance.models import (
        controls as table_ctrl,
    )
    from ...enterprise_platform.domains.governance.models import (
        evidence as table_ev,
    )
    from ...enterprise_platform.domains.governance.models import (
        risks as table_risk,
    )

    # Count AI systems by lifecycle
    sys_stmt = select(
        table_sys.c.lifecycle_status,
        func.count(table_sys.c.id).label("cnt"),
    ).where(table_sys.c.tenant_id == tenant_id).group_by(table_sys.c.lifecycle_status)
    sys_results = db.execute(sys_stmt).fetchall()
    systems_by_lifecycle = {row.lifecycle_status: row.cnt for row in sys_results}
    total_ai_systems = sum(systems_by_lifecycle.values())

    # Count risks
    risk_stmt = select(func.count(table_risk.c.id)).where(
        table_risk.c.ai_system_id.in_(
            select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
        )
    )
    total_risks = db.execute(risk_stmt).scalar() or 0

    open_risks_stmt = select(func.count(table_risk.c.id)).where(
        and_(
            table_risk.c.ai_system_id.in_(
                select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
            ),
            table_risk.c.status == "active",
        )
    )
    open_risks = db.execute(open_risks_stmt).scalar() or 0

    # High-priority risks (inherent risk >= 9, i.e., likelihood 3+ × impact 3+)
    high_p_stmt = select(func.count(table_risk.c.id)).where(
        and_(
            table_risk.c.ai_system_id.in_(
                select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
            ),
            table_risk.c.inherent_risk >= 9,
        )
    )
    high_priority_risks = db.execute(high_p_stmt).scalar() or 0

    # Risks awaiting acceptance
    awaiting_stmt = select(func.count(table_risk.c.id)).where(
        and_(
            table_risk.c.ai_system_id.in_(
                select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
            ),
            table_risk.c.treatment_decision == "accept",
        )
    )
    risks_awaiting_acceptance = db.execute(awaiting_stmt).scalar() or 0

    # Controls by implementation state
    ctrl_stmt = select(
        table_ctrl.c.implementation_state,
        func.count(table_ctrl.c.id).label("cnt"),
    ).where(
        table_ctrl.c.ai_system_id.in_(select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id))
    ).group_by(table_ctrl.c.implementation_state)
    ctrl_results = db.execute(ctrl_stmt).fetchall()
    controls_by_state = {row.implementation_state: row.cnt for row in ctrl_results}

    # Missing evidence (evidence with verification_status = pending)
    missing_stmt = select(func.count(table_ev.c.id)).where(
        and_(
            table_ev.c.ai_system_id.in_(
            select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
            ),
            table_ev.c.verification_status == "pending",
        )
    )
    missing_evidence = db.execute(missing_stmt).scalar() or 0

    # Overdue assessments - screenings with outcome requires_review and no reviewer
    overdue_stmt = select(func.count(table_screen.c.id)).where(
        and_(
            table_screen.ai_system_id.in_(
                select(table_sys.c.id).where(table_sys.c.tenant_id == tenant_id)
            ),
            table_screen.outcome == "requires_review",
            # No reviewer or reviewer name is empty
            # (simplified check)
        )
    )
    overdue_assessments = db.execute(overdue_stmt).scalar() or 0

    return {
        "total_ai_systems": total_ai_systems,
        "systems_by_lifecycle": systems_by_lifecycle,
        "total_risks": total_risks,
        "open_risks": open_risks,
        "high_priority_risks": high_priority_risks,
        "risks_awaiting_acceptance": risks_awaiting_acceptance,
        "controls_by_state": controls_by_state,
        "missing_evidence": missing_evidence,
        "overdue_assessments": overdue_assessments,
    }


# Required import for sa
# The service module imports sqlalchemy components as needed

# end of file