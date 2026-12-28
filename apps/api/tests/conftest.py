"""Test fixtures.

Database tests need TEST_DATABASE_URL pointing to a DISPOSABLE PostgreSQL with
pgvector: the fixture runs the migrations and empties every table. Without the
variable they are skipped, so they can never touch a real database by accident.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL")
ROOT = Path(__file__).resolve().parents[3]

# Set before the application is imported; a local .env must not influence tests.
os.environ["DATABASE_URL"] = TEST_URL or "postgresql+psycopg://nobody@127.0.0.1:1/none"
os.environ["APP_AUTH_MODE"] = "DEMO"
os.environ["ENVIRONMENT"] = "test"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from enterprise_platform.database import Base, get_engine, get_session_factory  # noqa: E402
from enterprise_platform.main import app  # noqa: E402


@pytest.fixture(scope="session")
def migrated():
    if not TEST_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


@pytest.fixture
def db_ready(migrated):
    """Empty every application table and load the demo identities."""
    from enterprise_platform.seed_demo import seed

    tables = ", ".join([t.name for t in Base.metadata.sorted_tables] + ["model_registry"])
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    with get_session_factory()() as db:
        seed(db)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def as_user(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
