from __future__ import annotations

import asyncio
import json
import subprocess
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from enterprise_platform.core.config import get_settings
from enterprise_platform.database import get_async_session

app = FastAPI(
    title="Enterprise AI Platform API",
    version=get_settings().APP_VERSION,
    description="Integrated enterprise platform for AI Engineering, agent orchestration, and RAG.",
)


@app.get("/health/live", include_in_schema=False)
async def health_live() -> JSONResponse:
    """Liveness endpoint - does not require database connectivity."""
    return JSONResponse({"status": "alive"})


@app.get("/health/ready", include_in_schema=False)
async def health_ready() -> JSONResponse:
    """Readiness endpoint - verifies actual database availability."""
    try:
        async with get_async_session() as session:
            await session.execute("SELECT 1")
        return JSONResponse({"status": "ready", "database": "connected"})
    except Exception as e:
        return JSONResponse(
            {"status": "not ready", "database": f"error: {str(e)[:100]}"},
            status_code=503,
        )


@app.get("/api/v1/system/status")
async def system_status() -> dict[str, Any]:
    """Return actual system status including database availability."""
    settings = get_settings()
    db_status = "unavailable"
    pg_version = None
    pgvector_version = None
    migration_revision = "none"

    try:
        async with get_async_session() as session:
            # Check database connectivity
            result = await session.execute("SELECT 1")
            db_status = "connected"

            # Try to get PostgreSQL version
            try:
                result = await session.execute("SELECT version()")
                pg_version = result.scalar_one_or_none()
            except Exception:
                pass

            # Check pgvector extension
            try:
                result = await session.execute("SELECT pg_extension_version('vector')")
                pgvector_version = result.scalar_one_or_none()
            except Exception:
                pass

            # Get current Alembic revision
            try:
                result = subprocess.run(
                    ["alembic", "current"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                migration_revision = result.stdout.strip() or "none"
            except Exception:
                pass
    except Exception:
        db_status = "unavailable"

    return {
        "application_version": settings.APP_VERSION,
        "runtime_environment": settings.ENVIRONMENT,
        "database_status": db_status,
        "postgresql_version": pg_version,
        "pgvector_version": pgvector_version,
        "current_migration": migration_revision,
    }
