"""Governance business logic. Every read and write is scoped to one tenant."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from enterprise_platform.domains.governance.models import (
    AIActScreening,
    AISystem,
    Control,
    Evidence,
    Risk,
)

IMPLEMENTATION_STATES = (
    "implemented",
    "partially_implemented",
    "documented",
    "not_implemented",
    "not_applicable",
)


def _owned_systems(tenant_id: int) -> Select:
    return select(AISystem.id).where(AISystem.tenant_id == tenant_id)


def _scoped(model: type, tenant_id: int) -> Select:
    """Select rows of model that belong to the tenant."""
    if model in (AISystem, Control):
        return select(model).where(model.tenant_id == tenant_id)
    return select(model).where(model.ai_system_id.in_(_owned_systems(tenant_id)))


def _get(db: Session, model: type, tenant_id: int, *where: Any) -> Any | None:
    return db.scalars(_scoped(model, tenant_id).where(*where)).first()


def _list(
    db: Session, model: type, tenant_id: int, filters: dict[str, Any], skip: int, limit: int
) -> list[Any]:
    stmt = _scoped(model, tenant_id)
    for column, value in filters.items():
        if value is not None:
            stmt = stmt.where(getattr(model, column) == value)
    return list(db.scalars(stmt.order_by(model.id.desc()).offset(skip).limit(limit)))


def _save(db: Session, obj: Any) -> Any:
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def _apply(db: Session, obj: Any | None, allowed: set[str], changes: dict[str, Any]) -> Any | None:
    if obj is None:
        return None
    for key, value in changes.items():
        if key in allowed:
            setattr(obj, key, value)
    return _save(db, obj)


def _require_system(db: Session, tenant_id: int, ai_system_id: int | None) -> None:
    if ai_system_id is None or get_ai_system(db, ai_system_id, tenant_id) is None:
        raise LookupError("AI system not found")


# AI systems -----------------------------------------------------------------


def create_ai_system(db: Session, *, tenant_id: int, **values: Any) -> AISystem:
    return _save(db, AISystem(tenant_id=tenant_id, **values))


def get_ai_system(db: Session, system_id: int, tenant_id: int) -> AISystem | None:
    return _get(db, AISystem, tenant_id, AISystem.id == system_id)


def list_ai_systems(
    db: Session,
    *,
    tenant_id: int,
    lifecycle_status: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[AISystem]:
    return _list(db, AISystem, tenant_id, {"lifecycle_status": lifecycle_status}, skip, limit)


def update_ai_system(db: Session, *, system_id: int, tenant_id: int, **changes: Any):
    allowed = {"name", "description", "version", "owner", "business_unit", "lifecycle_status"}
    return _apply(db, get_ai_system(db, system_id, tenant_id), allowed, changes)


def delete_ai_system(db: Session, *, system_id: int, tenant_id: int) -> bool:
    """Soft delete: mark as deprecated."""
    updated = update_ai_system(
        db, system_id=system_id, tenant_id=tenant_id, lifecycle_status="deprecated"
    )
    return updated is not None


# Risks ----------------------------------------------------------------------


def create_risk(db: Session, *, tenant_id: int, ai_system_id: int, **values: Any) -> Risk:
    _require_system(db, tenant_id, ai_system_id)
    risk = Risk(ai_system_id=ai_system_id, status="active", **values)
    risk.inherent_risk = (risk.likelihood or 1) * (risk.impact or 1)
    return _save(db, risk)


def get_risk(db: Session, risk_id: int, tenant_id: int) -> Risk | None:
    return _get(db, Risk, tenant_id, Risk.id == risk_id)


def list_risks(
    db: Session,
    *,
    tenant_id: int,
    ai_system_id: int | None = None,
    category: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Risk]:
    filters = {"ai_system_id": ai_system_id, "category": category, "status": status}
    return _list(db, Risk, tenant_id, filters, skip, limit)


def update_risk(db: Session, *, risk_id: int, tenant_id: int, **changes: Any) -> Risk | None:
    allowed = {
        "category", "title", "description", "threat_or_failure_scenario",
        "asset_or_stakeholder_affected", "existing_safeguards", "likelihood", "impact",
        "residual_likelihood", "residual_impact", "mitigation_actions", "treatment_decision",
        "risk_owner", "target_date", "review_date", "status",
    }
    risk = get_risk(db, risk_id, tenant_id)
    if risk is None:
        return None
    for key, value in changes.items():
        if key in allowed:
            setattr(risk, key, value)
    risk.inherent_risk = (risk.likelihood or 1) * (risk.impact or 1)
    risk.residual_risk = (risk.residual_likelihood or 1) * (risk.residual_impact or 1)
    return _save(db, risk)


def soft_delete_risk(db: Session, *, risk_id: int, tenant_id: int) -> bool:
    return update_risk(db, risk_id=risk_id, tenant_id=tenant_id, status="closed") is not None


# Controls -------------------------------------------------------------------


def _check_state(state: str | None) -> None:
    if state is not None and state not in IMPLEMENTATION_STATES:
        raise ValueError(f"Invalid implementation state: {state}")


def create_control(db: Session, *, tenant_id: int, **values: Any) -> Control:
    _check_state(values.get("implementation_state"))
    risk_id = values.get("mapped_to_risk_id")
    if risk_id is not None and get_risk(db, risk_id, tenant_id) is None:
        raise LookupError("Mapped risk not found")
    return _save(db, Control(tenant_id=tenant_id, **values))


def get_control(db: Session, control_id: str, framework: str, tenant_id: int) -> Control | None:
    return _get(
        db, Control, tenant_id, Control.control_id == control_id, Control.framework == framework
    )


def list_controls(
    db: Session,
    *,
    tenant_id: int,
    framework: str | None = None,
    implementation_state: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Control]:
    filters = {"framework": framework, "implementation_state": implementation_state}
    return _list(db, Control, tenant_id, filters, skip, limit)


def update_control(db: Session, *, control_id: str, framework: str, tenant_id: int, **changes: Any):
    _check_state(changes.get("implementation_state"))
    risk_id = changes.get("mapped_to_risk_id")
    if risk_id is not None and get_risk(db, risk_id, tenant_id) is None:
        raise LookupError("Mapped risk not found")
    allowed = {
        "control_title", "control_objective", "applicability_conditions",
        "implementation_guidance", "expected_evidence", "verification_method",
        "control_owner", "implementation_state", "mapped_to_risk_id", "mapped_to_framework",
    }
    return _apply(db, get_control(db, control_id, framework, tenant_id), allowed, changes)


# Evidence -------------------------------------------------------------------


def create_evidence(db: Session, *, tenant_id: int, ai_system_id: int, **values: Any) -> Evidence:
    _require_system(db, tenant_id, ai_system_id)
    risk_id, control_id = values.get("risk_id"), values.get("control_id")
    if risk_id is not None and get_risk(db, risk_id, tenant_id) is None:
        raise LookupError("Risk not found")
    if control_id is not None and _get(db, Control, tenant_id, Control.id == control_id) is None:
        raise LookupError("Control not found")
    return _save(db, Evidence(ai_system_id=ai_system_id, **values))


def get_evidence(db: Session, evidence_id: str, tenant_id: int) -> Evidence | None:
    return _get(db, Evidence, tenant_id, Evidence.evidence_id == evidence_id)


def list_evidence(
    db: Session,
    *,
    tenant_id: int,
    ai_system_id: int | None = None,
    evidence_type: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Evidence]:
    filters = {"ai_system_id": ai_system_id, "evidence_type": evidence_type}
    return _list(db, Evidence, tenant_id, filters, skip, limit)


def update_evidence(db: Session, *, evidence_id: str, tenant_id: int, **changes: Any):
    allowed = {
        "title", "description", "evidence_type", "source", "source_uri", "sha256_digest",
        "file_path", "review_date", "expiration_date", "evidence_owner",
        "verification_status", "associated_test_run_id",
    }
    return _apply(db, get_evidence(db, evidence_id, tenant_id), allowed, changes)


# EU AI Act screenings -------------------------------------------------------


def create_ai_act_screening(
    db: Session, *, tenant_id: int, ai_system_id: int, **values: Any
) -> AIActScreening:
    _require_system(db, tenant_id, ai_system_id)
    return _save(db, AIActScreening(ai_system_id=ai_system_id, **values))


def get_ai_act_screening(db: Session, screening_id: int, tenant_id: int) -> AIActScreening | None:
    return _get(db, AIActScreening, tenant_id, AIActScreening.id == screening_id)


def list_ai_act_screenings(
    db: Session,
    *,
    tenant_id: int,
    ai_system_id: int | None = None,
    outcome: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[AIActScreening]:
    filters = {"ai_system_id": ai_system_id, "outcome": outcome}
    return _list(db, AIActScreening, tenant_id, filters, skip, limit)


def update_ai_act_screening(db: Session, *, screening_id: int, tenant_id: int, **changes: Any):
    allowed = {
        "provider_role", "intended_purpose", "sector", "deployment_context", "affected_persons",
        "decisions_about_natural_persons", "human_oversight_exists", "uses_general_purpose_ai",
        "uses_prohibited_practices", "transparency_obligations", "answers",
        "potentially_relevant_provisions", "risk_or_classification_indicators",
        "unanswered_questions", "review_requirements", "reviewer", "legal_reference_version",
        "outcome",
    }
    screening = get_ai_act_screening(db, screening_id, tenant_id)
    return _apply(db, screening, allowed, changes)


# Dashboard ------------------------------------------------------------------


def get_dashboard_summary(db: Session, *, tenant_id: int) -> dict[str, Any]:
    def count(model: type, *where: Any) -> int:
        rows = _scoped(model, tenant_id).where(*where).subquery()
        return db.scalar(select(func.count()).select_from(rows)) or 0

    def grouped(model: type, column: str) -> dict[str, int]:
        rows = _scoped(model, tenant_id).subquery()
        stmt = select(rows.c[column], func.count()).group_by(rows.c[column])
        return {key: total for key, total in db.execute(stmt)}

    systems = grouped(AISystem, "lifecycle_status")
    return {
        "total_ai_systems": sum(systems.values()),
        "systems_by_lifecycle": systems,
        "total_risks": count(Risk),
        "open_risks": count(Risk, Risk.status == "active"),
        "high_priority_risks": count(Risk, Risk.inherent_risk >= 9),
        "risks_awaiting_acceptance": count(Risk, Risk.treatment_decision == "accept"),
        "controls_by_state": grouped(Control, "implementation_state"),
        "missing_evidence": count(Evidence, Evidence.verification_status == "pending"),
        "overdue_assessments": count(AIActScreening, AIActScreening.outcome == "requires_review"),
    }
