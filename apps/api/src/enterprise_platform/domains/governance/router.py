"""Governance REST API. The tenant always comes from the authenticated principal."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from enterprise_platform.core.audit import record_audit
from enterprise_platform.core.auth import get_current_user, require_role
from enterprise_platform.database import get_db
from enterprise_platform.domains.governance import service
from enterprise_platform.domains.governance.schemas import (
    AISystemResponse,
    ControlResponse,
    DashboardSummary,
    RiskResponse,
)

router = APIRouter(tags=["governance"])
writer = require_role("operator")


def _create(db: Session, user: dict[str, Any], kind: str, create, **values: Any):
    """Run a service create call, audit it and map domain errors to HTTP."""
    try:
        obj = create(db, tenant_id=user["tenant_id"], **values)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, f"Duplicate or inconsistent {kind}") from None
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    record_audit(db, user, f"governance.{kind}.create", resource_type=kind, resource_id=obj.id)
    db.commit()
    return obj


@router.post("/ai-systems", response_model=AISystemResponse, status_code=201)
def create_ai_system(
    system_identifier: str = Query(..., min_length=1, max_length=100),
    name: str = Query(..., min_length=1, max_length=200),
    description: str | None = Query(None, max_length=500),
    version: str | None = Query(None, max_length=50),
    owner: str | None = Query(None, max_length=100),
    business_unit: str | None = Query(None, max_length=100),
    lifecycle_status: str = Query("prototype", max_length=30),
    db: Session = Depends(get_db),
    user: dict = Depends(writer),
):
    return _create(
        db, user, "ai_system", service.create_ai_system,
        system_identifier=system_identifier, name=name, description=description,
        version=version, owner=owner, business_unit=business_unit,
        lifecycle_status=lifecycle_status,
    )


@router.get("/ai-systems", response_model=list[AISystemResponse])
def list_ai_systems(
    lifecycle_status: str | None = Query(None, max_length=30),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return service.list_ai_systems(
        db, tenant_id=user["tenant_id"], lifecycle_status=lifecycle_status, skip=skip, limit=limit
    )


@router.get("/ai-systems/{system_id}", response_model=AISystemResponse)
def get_ai_system(
    system_id: int, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
):
    obj = service.get_ai_system(db, system_id, user["tenant_id"])
    if obj is None:
        raise HTTPException(404, "AI system not found")
    return obj


@router.post("/risks", response_model=RiskResponse, status_code=201)
def create_risk(
    ai_system_id: int = Query(..., ge=1),
    risk_identifier: str = Query(..., min_length=1, max_length=50),
    title: str = Query(..., min_length=1, max_length=200),
    category: str | None = Query(None, max_length=50),
    description: str | None = Query(None, max_length=1000),
    threat_or_failure_scenario: str | None = Query(None, max_length=1000),
    asset_or_stakeholder_affected: str | None = Query(None, max_length=500),
    existing_safeguards: str | None = Query(None, max_length=1000),
    likelihood: int = Query(1, ge=1, le=5),
    impact: int = Query(1, ge=1, le=5),
    mitigation_actions: str | None = Query(None, max_length=1000),
    treatment_decision: str | None = Query(None, pattern="^(mitigate|avoid|transfer|accept)$"),
    risk_owner: str | None = Query(None, max_length=100),
    target_date: date | None = None,
    review_date: date | None = None,
    db: Session = Depends(get_db),
    user: dict = Depends(writer),
):
    return _create(
        db, user, "risk", service.create_risk,
        ai_system_id=ai_system_id, risk_identifier=risk_identifier, title=title,
        category=category, description=description,
        threat_or_failure_scenario=threat_or_failure_scenario,
        asset_or_stakeholder_affected=asset_or_stakeholder_affected,
        existing_safeguards=existing_safeguards, likelihood=likelihood, impact=impact,
        mitigation_actions=mitigation_actions, treatment_decision=treatment_decision,
        risk_owner=risk_owner, target_date=target_date, review_date=review_date,
    )


@router.get("/risks", response_model=list[RiskResponse])
def list_risks(
    ai_system_id: int | None = Query(None, ge=1),
    category: str | None = Query(None, max_length=50),
    status: str | None = Query(None, max_length=30),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return service.list_risks(
        db, tenant_id=user["tenant_id"], ai_system_id=ai_system_id, category=category,
        status=status, skip=skip, limit=limit,
    )


@router.get("/risks/{risk_id}", response_model=RiskResponse)
def get_risk(risk_id: int, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    obj = service.get_risk(db, risk_id, user["tenant_id"])
    if obj is None:
        raise HTTPException(404, "Risk not found")
    return obj


@router.post("/controls", response_model=ControlResponse, status_code=201)
def create_control(
    control_id: str = Query(..., min_length=1, max_length=50),
    framework: str = Query(..., min_length=1, max_length=50),
    control_title: str = Query(..., min_length=1, max_length=200),
    framework_version: str | None = Query(None, max_length=20),
    clause_reference: str | None = Query(None, max_length=100),
    control_objective: str | None = None,
    applicability_conditions: str | None = Query(None, max_length=500),
    implementation_guidance: str | None = Query(None, max_length=1000),
    expected_evidence: str | None = Query(None, max_length=500),
    verification_method: str | None = Query(None, max_length=500),
    control_owner: str | None = Query(None, max_length=100),
    implementation_state: str = Query("not_implemented", max_length=30),
    mapped_to_risk_id: int | None = Query(None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(writer),
):
    return _create(
        db, user, "control", service.create_control,
        control_id=control_id, framework=framework, control_title=control_title,
        framework_version=framework_version, clause_reference=clause_reference,
        control_objective=control_objective, applicability_conditions=applicability_conditions,
        implementation_guidance=implementation_guidance, expected_evidence=expected_evidence,
        verification_method=verification_method, control_owner=control_owner,
        implementation_state=implementation_state, mapped_to_risk_id=mapped_to_risk_id,
    )


@router.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    return service.get_dashboard_summary(db, tenant_id=user["tenant_id"])
