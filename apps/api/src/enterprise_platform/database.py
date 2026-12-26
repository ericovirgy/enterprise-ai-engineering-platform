from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from enterprise_platform.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

def _create_engine(settings: Any) -> AsyncEngine:
    """Create async engine from settings."""
    return create_async_engine(
        settings.get_database_url(),
        echo=False,
        future=True,
)

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    """Get or create the async engine."""
    global _engine
    if _engine is None:
        _engine = _create_engine(get_settings())
    return _engine

async_session_factory = sessionmaker(
    bind=get_engine(),
    class_=AsyncSession,
    expire_on_commit=False,
    future=True,
)


def get_async_session():
    """Dependency to get an async database session."""
    return async_session_factory()