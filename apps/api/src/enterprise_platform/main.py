from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from enterprise_platform.core.config import get_settings
from enterprise_platform.core.observability import init_tracing
from enterprise_platform.domains.governance.router import router as governance_router
from enterprise_platform.domains.knowledge.router import router as knowledge_router

app = FastAPI(
    title="Enterprise AI Platform API",
    version=get_settings().APP_VERSION,
    description="Integrated enterprise platform for AI Engineering, agent orchestration, and RAG.",
)

init_tracing(
    enable_otlp=False,  # OTLP disabled by default; enable via env var if collector is available
    service_name="enterprise-ai-platform"
)

# Include knowledge routes
app.include_router(knowledge_router)
app.include_router(governance_router, prefix="/api/v1/governance", tags=["governance"])

@app.get("/health/live", include_in_schema=False)
async def health_live() -> JSONResponse:
    return JSONResponse(content={"status": "live"})

@app.get("/health/ready", include_in_schema=False)
async def health_ready() -> JSONResponse:
    return JSONResponse(content={"status": "ready"})