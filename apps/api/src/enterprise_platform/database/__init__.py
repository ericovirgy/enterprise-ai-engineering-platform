"""Canonical SQLAlchemy Base, engines and session dependencies."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from enterprise_platform.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models (single metadata registry)."""


@lru_cache
def get_engine() -> Engine:
    """Synchronous engine, created on first use (never at import time)."""
    return create_engine(get_settings().get_database_url(), pool_pre_ping=True)


@lru_cache
def get_async_engine() -> AsyncEngine:
    return create_async_engine(get_settings().get_database_url(), pool_pre_ping=True)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


@lru_cache
def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=get_async_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, rolled back on error, always closed."""
    session = get_session_factory()()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def get_async_db() -> AsyncIterator[AsyncSession]:
    """Async counterpart of get_db."""
    async with get_async_session_factory()() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


def reset_engines() -> None:
    """Dispose cached engines (used by tests after changing settings)."""
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    for cached in (get_engine, get_async_engine, get_session_factory, get_async_session_factory):
        cached.cache_clear()
