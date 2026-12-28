"""Simple tests for the Enterprise AI Platform backend."""

import pytest
from fastapi.testclient import TestClient

from enterprise_platform.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    with TestClient(app) as c:
        yield c


def test_health_live(client: TestClient) -> None:
    """Test the liveness endpoint."""
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_system_status(client: TestClient) -> None:
    """Test the system status endpoint."""
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert "application_version" in data
    assert "database_status" in data
