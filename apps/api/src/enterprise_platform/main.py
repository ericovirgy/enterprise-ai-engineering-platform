from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from enterprise_platform.agents.agent_router import router as agent_router
from enterprise_platform.agents.approval_router import router as approval_router
from enterprise_platform.agents.tool_registry import list_tools
from enterprise_platform.core.auth import get_current_user, require_role
from enterprise_platform.core.config import get_settings
from enterprise_platform.core.observability import init_tracing
from enterprise_platform.database import get_db, get_engine
from enterprise_platform.database.models import AuditEvent
from enterprise_platform.domains.governance.router import router as governance_router
from enterprise_platform.domains.knowledge.router import router as knowledge_router

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Enterprise AI Platform API",
    version=get_settings().APP_VERSION,
    description="Agent workflows with human approval, grounded RAG and AI governance.",
)

init_tracing(service_name="enterprise-ai-platform")


def _database_ok() -> bool:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.warning("Database check failed: %s", type(exc).__name__)
        return False


@app.get("/health/live", include_in_schema=False)
def health_live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", include_in_schema=False)
def health_ready() -> JSONResponse:
    ready = _database_ok()
    return JSONResponse(
        {"status": "ready" if ready else "database_unavailable"},
        status_code=200 if ready else 503,
    )


system = APIRouter(prefix="/api/v1", tags=["system"])


@system.get("/system/status")
def system_status() -> dict[str, str]:
    settings = get_settings()
    return {
        "application_version": settings.APP_VERSION,
        "database_status": "available" if _database_ok() else "unavailable",
        "auth_mode": settings.APP_AUTH_MODE,
    }


@system.get("/tool-registry")
def tool_registry(user: dict = Depends(get_current_user)) -> dict[str, Any]:
    return {
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "risk_level": tool.risk_level.value,
                "approval_required": tool.approval_required,
            }
            for tool in list_tools()
        ]
    }


@system.get("/audit-events")
def audit_events(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("approver")),
) -> dict[str, Any]:
    stmt = (
        select(AuditEvent)
        .where(AuditEvent.tenant_id == user["tenant_id"])
        .order_by(AuditEvent.id.desc())
        .limit(limit)
    )
    return {
        "events": [
            {
                "id": e.id,
                "user_id": e.user_id,
                "action": e.action,
                "resource_type": e.resource_type,
                "resource_id": e.resource_id,
                "outcome": e.outcome,
                "correlation_id": e.correlation_id,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in db.scalars(stmt)
        ]
    }


app.include_router(system)
app.include_router(knowledge_router)
app.include_router(governance_router, prefix="/api/v1/governance")
app.include_router(agent_router)
app.include_router(approval_router)
