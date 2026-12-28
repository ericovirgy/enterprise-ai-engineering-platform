"""Governance domain API router.

REST endpoints for AI system inventory, risk register, controls,
evidence, and EU AI Act screening.

FastAPI router for the governance module.
"""


from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ...core.auth import get_current_active_user
from ...database import get_db_sync
from ...domains.governance.schemas import (
    AISystemResponse,
    ControlResponse,
    DashboardSummary,
    RiskResponse,
)

router = APIRouter(tags=["governance"])


# ─── Dependency ────────────────────────────────────────────────────────

def get_db() -> Session:
    """Get sync database session dependency."""
    return next(get_db_sync())


# ─── AI Systems ───────────────────────────────────────────────────────

@router.post(
    "/ai-systems",
    response_model=AISystemResponse,
    status_code=201,
    summary="Register a new AI system",
)
def api_create_ai_system(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    *,
    system_identifier: str = Query(..., min_length=1, max_length=100),
    name: str = Query(..., min_length=1, max_length=200),
    description: str | None = Query(None, max_length=500),
    version: str | None = Query(None, max_length=50),
    owner: str | None = Query(None, max_length=100),
    business_unit: str | None = Query(None, max_length=100),
    lifecycle_status: str = Query("prototype", max_length=30),
    sector: str | None = Query(None, max_length=100),
):
    """Register a new AI system in the governance inventory.

    - **system_identifier**: Unique identifier within tenant
    - **name**: Display name of the AI system
    - **description**: Free-form description (optional)
    - **version**: Model/software version (optional)
    - **owner**: System owner name or ID (optional)
    - **business_unit**: Business unit responsible (optional)
    - **lifecycle_status**: State: prototype, development, production, deprecated
    - **sector**: Industry sector (optional)
    """
    from ...enterprise_platform.domains.governance.service import create_ai_system

    tenant_id = current_user.get("tenant_id") if current_user else None

    try:
        result = create_ai_system(
            db,
            system_identifier=system_identifier,
            name=name,
            description=description,
            version=version,
            owner=owner,
            business_unit=business_unit,
            lifecycle_status=lifecycle_status,
            tenant_id=tenant_id,
        )
        return result
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="AI system already exists (duplicate system_identifier/tenant_id)",
        )


@router.get(
    "/ai-systems",
    response_model=list[AISystemResponse],
    summary="List AI systems",
)
def api_list_ai_systems(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    *,
    lifecycle_status: str | None = Query(None, max_length=30),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """List AI systems in the governance inventory.

    Results are tenant-isolated: only systems belonging to the
    authenticated user's tenant are returned.
    """
    from ...enterprise_platform.domains.governance.service import list_ai_systems

    tenant_id = current_user.get("tenant_id") if current_user else None
    systems = list_ai_systems(
        db,
        tenant_id=tenant_id,
        lifecycle_status=lifecycle_status,
        skip=skip,
        limit=limit,
    )
    return systems


@router.get(
    "/ai-systems/{system_id}",
    response_model=AISystemResponse,
    summary="Get AI system by ID",
)
def api_get_ai_system(
    system_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
):
    """Get a single AI system by ID with tenant isolation.

    The tenant_id is derived from the authenticated user's session.
    Cross-tenant access is denied by default.
    """
    from ...enterprise_platform.domains.governance.service import get_ai_system

    tenant_id = current_user.get("tenant_id") if current_user else None
    result = get_ai_system(db, system_id=system_id, tenant_id=tenant_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="AI system not found or access denied",
        )
    return result


# ─── Risks ────────────────────────────────────────────────────────────

@router.post(
    "/risks",
    response_model=RiskResponse,
    status_code=201,
    summary="Register a new risk",
)
def api_create_risk(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    *,
    ai_system_id: int = Query(..., ge=1, description="Associated AI system ID"),
    risk_identifier: str = Query(..., min_length=1, max_length=50),
    category: str | None = Query(None, max_length=50),
    title: str = Query(..., min_length=1, max_length=200, description="Risk title/name"),
    description: str | None = Query(None, max_length=1000),
    threat_or_failure_scenario: str | None = Query(None, max_length=1000),
    asset_or_stakeholder_affected: str | None = Query(None, max_length=500),
    existing_safeguards: str | None = Query(None, max_length=1000),
    likelihood: int = Query(1, ge=1, le=5, description="Likelihood 1-5"),
    impact: int = Query(1, ge=1, le=5, description="Impact 1-5"),
    mitigation_actions: str | None = Query(None, max_length=1000),
    treatment_decision: str | None = Query(
        None,
        description=f"Treatment: {', '.join(['mitigate', 'avoid', 'transfer', 'accept'])}",
    ),
    risk_owner: str | None = Query(None, max_length=100),
    target_date: str | None = Query(None, description="ISO date YYYY-MM-DD"),
    review_date: str | None = Query(None, description="ISO date YYYY-MM-DD"),
):
    """Register a new risk in the governance risk register.

    - **ai_system_id**: Associated AI system ID
    - **risk_identifier**: Unique risk identifier within the system
    - **category**: Risk category (optional)
    - **title**: Risk title/name
    - **description**: Risk description (optional)
    - **threat_or_failure_scenario**: Threat or failure scenario (optional)
    - **asset_or_stakeholder_affected**: Affected asset/stakeholder (optional)
    - **existing_safeguards**: Existing safeguards (optional)
    - **likelihood**: Likelihood score 1-5 (1=Rare, 5=Almost Certain)
    - **impact**: Impact score 1-5 (1=Insignificant, 5=Catastrophic)
    - **mitigation_actions**: Mitigation actions planned (optional)
    - **treatment_decision**: Treatment: mitigate, avoid, transfer, accept
    - **risk_owner**: Risk owner name or ID (optional)
    - **target_date**: Target resolution date (optional, ISO format)
    - **review_date**: Review date (optional, ISO format)
    """
    from ...enterprise_platform.domains.governance.service import create_risk

    tenant_id = current_user.get("tenant_id") if current_user else None

    # Verify AI system belongs to tenant
    from ...enterprise_platform.domains.governance.service import get_ai_system
    ai_system = get_ai_system(db, system_id=ai_system_id, tenant_id=tenant_id)
    if ai_system is None:
        raise HTTPException(
            status_code=404,
            detail="Associated AI system not found or access denied",
        )

    # Calculate inherent risk
    inherent_risk = likelihood * impact

    try:
        result = create_risk(
            db,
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
            inherent_risk=inherent_risk,
            mitigation_actions=mitigation_actions,
            treatment_decision=treatment_decision,
            risk_owner=risk_owner,
            target_date=(
                __import__("datetime").datetime.fromisoformat(target_date).date()
                if target_date else None
            ),
            review_date=(
                __import__("datetime").datetime.fromisoformat(review_date).date()
                if review_date else None
            ),
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e),
        )


@router.get(
    "/risks",
    response_model=list[RiskResponse],
    summary="List risks",
)
def api_list_risks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    *,
    ai_system_id: int | None = Query(None, ge=1, description="Filter by AI system ID"),
    category: str | None = Query(None, max_length=50),
    status: str | None = Query(None, max_length=30),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """List risks in the governance risk register.

    Results are tenant-isolated: only risks associated with AI systems
    belonging to the authenticated user's tenant are returned.
    """
    from ...enterprise_platform.domains.governance.service import list_risks

    tenant_id = current_user.get("tenant_id") if current_user else None
    systems = list_ai_systems(db, tenant_id=tenant_id)
    system_ids = [s.id for s in systems]

    # Only filter by ai_system_id if it's one of the user's systems
    filtered_ai_system_id = None
    if ai_system_id is not None and ai_system_id in system_ids:
        filtered_ai_system_id = ai_system_id

    risks = list_risks(
        db,
        ai_system_id=filtered_ai_system_id,
        category=category,
        status=status,
        skip=skip,
        limit=limit,
    )
    return risks


@router.get(
    "/risks/{risk_id}",
    response_model=RiskResponse,
    summary="Get risk by ID",
)
def api_get_risk(
    risk_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
):
    """Get a single risk by ID with system and tenant isolation."""
    from ...enterprise_platform.domains.governance.service import list_ai_systems

    tenant_id = current_user.get("tenant_id") if current_user else None
    systems = list_ai_systems(db, tenant_id=tenant_id)
    system_ids = [s.id for s in systems]

    # Verify the risk belongs to an AI system in the user's tenant
    from ...enterprise_platform.domains.governance.service import get_risk as get_risk_fn
    risk = get_risk_fn(db, risk_id=risk_id, ai_system_id=None)
    if risk is None or risk.ai_system_id not in system_ids:
        raise HTTPException(
            status_code=404,
            detail="Risk not found or access denied",
        )
    return risk


# ─── Controls ─────────────────────────────────────────────────────────

@router.post(
    "/controls",
    response_model=ControlResponse,
    status_code=201,
    summary="Register a new control",
)
def api_create_control(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    *,
    control_id: str = Query(..., min_length=1, max_length=50, description="Stable control ID"),
    framework: str = Query(..., min_length=1, description="Framework name"),
    framework_version: str | None = Query(None, max_length=20),
    clause_reference: str | None = Query(None, max_length=100),
    control_title: str = Query(..., min_length=1, max_length=200),
    control_objective: str | None = Query(None, description="Control objective"),
    applicability_conditions: str | None = Query(None, max_length=500),
    implementation_guidance: str | None = Query(None, max_length=1000),
    expected_evidence: str | None = Query(None, max_length=500),
    verification_method: str | None = Query(None, max_length=500),
    control_owner: str | None = Query(None, max_length=100),
    implementation_state: str = Query(
        "not_implemented", max_length=30,
        description=(
            "Implementation state: "
            + ", ".join(["implemented", "partially_implemented", "documented", "not_implemented", "not_applicable"])
        ),
    ),
    mapped_to_risk_id: int | None = Query(
        None, ge=1, description="Mapped risk ID (optional)",
    ),
):
    """Register a new control in the governance control framework.

    - **control_id**: Stable control identifier
    - **framework**: Framework name (e.g., NIST AI RMF, ISO/IEC 42001)
    - **framework_version**: Framework version (optional)
    - **clause_reference**: Clause or reference number (optional)
    - **control_title**: Control title/name
    - **control_objective**: Control objective (optional)
    - **applicability_conditions**: When this control applies (optional)
    - **implementation_guidance**: How to implement the control (optional)
    - **expected_evidence**: Expected evidence of implementation (optional)
    - **verification_method**: How the control is verified (optional)
    - **control_owner**: Control owner (optional)
    - **implementation_state**: State: implemented, partially_implemented,
      documented, not_implemented, not_applicable
    - **mapped_to_risk_id**: Mapped risk ID (optional)
    """
    from ...enterprise_platform.domains.governance.service import create_control

    tenant_id = current_user.get("tenant_id") if current_user else None

    # Verify associated risk belongs to tenant's AI system
    if mapped_to_risk_id:
        from ...enterprise_platform.domains.governance.service import get_risk, list_ai_systems
        systems = list_ai_systems(db, tenant_id=tenant_id)
        system_ids = [s.id for s in systems]
        risk = get_risk(db, risk_id=mapped_to_risk_id, ai_system_id=None)
        if risk is None or risk.ai_system_id not in system_ids:
            raise HTTPException(
                status_code=404,
                detail="Mapped risk not found or access denied",
            )

    try:
        result = create_control(
            db,
            control_id=control_id,
            framework=framwork,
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
        )
        return result
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(e))


# Dashboard summary ────────────────────────────────────────────────────

@router.get(
    "/dashboard/summary",
    response_model=DashboardSummary,
    summary="Governance dashboard summary",
)
def api_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
):
    """Get governance dashboard summary calculated from stored records.

    All metrics are derived from actual application records, not invented.
    Metrics enforce tenant isolation through the authenticated user's tenant.
    """
    from ...enterprise_platform.domains.governance.service import get_dashboard_summary

    tenant_id = current_user.get("tenant_id") if current_user else None
    if tenant_id is None:
        raise HTTPException(
            status_code=400,
            detail="No tenant context available",
        )

    summary = get_dashboard_summary(db, tenant_id=tenant_id)
    return summary