from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from enterprise_platform.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


# Engine is created lazily on first access, not at import time
_engine: Any = None


def _create_engine(settings: Any) -> Any:
    """Create async engine from settings."""
    return create_async_engine(
        settings.get_database_url(),
        echo=False,
        future=True,
    )


def get_engine() -> Any:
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


async def get_async_session() -> Any:
    """Async context manager to get an async database session."""
    async with async_session_factory() as session:
        return session


def get_db():
    """Dependency for FastAPI to get a database session.
    
    Returns a session that FastAPI will manage the lifecycle of.
    """

    # This returns a session factory callable that FastAPI can use
    return async_session_factory
def get_db_sync() -> Session:
    """Dependency for FastAPI to get a sync database session.
    
    Returns a sync session that FastAPI will manage the lifecycle of.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session as SessionType

    from enterprise_platform.core.config import get_settings
    settings = get_settings()
    engine = create_engine(settings.get_database_url())
    return sessionmaker(bind=engine, class_=SessionType)()
()
