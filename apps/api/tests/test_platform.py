"""Tests that need no database."""

from __future__ import annotations

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from enterprise_platform.agents.tool_registry import validate_tool_arguments
from enterprise_platform.core import config
from enterprise_platform.core.microsoft_auth import validate_token
from enterprise_platform.domains.knowledge.ingestion.service import (
    chunk_text,
    extract_text,
    normalize_text,
    validate_file,
)
from enterprise_platform.domains.knowledge.retrieval.hybrid import reciprocal_rank_fusion


def test_settings_defaults_env_and_env_file(monkeypatch, tmp_path):
    for name in ("DATABASE_URL", "POSTGRES_SERVER", "POSTGRES_PASSWORD", "POSTGRES_PASSWORD_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    assert config.Settings(_env_file=None).HOST == "127.0.0.1"
    (tmp_path / ".env").write_text("POSTGRES_SERVER=from-file\nUNRELATED=1\n")
    assert "from-file" in config.Settings(_env_file=".env").get_database_url()
    monkeypatch.setenv("POSTGRES_SERVER", "from-env")
    assert "from-env" in config.Settings(_env_file=".env").get_database_url()
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u@h/override")
    assert config.Settings().get_database_url().endswith("/override")


def test_password_is_quoted_and_read_from_file(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    secret = tmp_path / "pw"
    secret.write_text("p@ss/word\n")
    monkeypatch.setenv("POSTGRES_PASSWORD_FILE", str(secret))
    assert "p%40ss%2Fword@" in config.Settings(_env_file=None).get_database_url()


def test_liveness_and_openapi(client):
    assert client.get("/health/live").json() == {"status": "alive"}
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/approvals/{approval_id}/approve" in paths
    assert "/v1/knowledge/query" in paths


def test_unknown_identity_is_rejected(client):
    response = client.get("/api/v1/tool-registry", headers={"Authorization": "Bearer nope"})
    assert response.status_code == 401


def test_demo_mode_is_refused_in_production(client, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    assert client.get("/api/v1/tool-registry").status_code >= 401


def test_tool_arguments_are_validated():
    good = {"incident_id": "I1", "tenant_id": 1, "title": "t", "description": "d"}
    assert validate_tool_arguments("generate_demo_ticket", good)[0]
    assert not validate_tool_arguments("generate_demo_ticket", {**good, "extra": 1})[0]
    assert not validate_tool_arguments("generate_demo_ticket", {**good, "tenant_id": "1"})[0]
    assert not validate_tool_arguments("rm_rf", good)[0]


def test_entra_token_validation_with_local_key(monkeypatch):
    """Mock: a locally generated key stands in for Microsoft's signing keys."""
    from enterprise_platform.core import microsoft_auth

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    jwk.update(kid="test", use="sig", alg="RS256")
    claims = {
        "aud": "api://demo",
        "iss": "https://login.microsoftonline.com/t1/v2.0",
        "nbf": int(time.time()) - 5,
        "exp": int(time.time()) + 60,
        "tid": "t1",
        "oid": "user-oid",
    }
    token = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test"})

    class FakeClient:
        def __init__(self, *args, **kwargs): ...
        def __enter__(self):
            return self

        def __exit__(self, *args): ...
        def close(self): ...
        def get(self, url, timeout=None):
            payload = {"keys": [jwk], "jwks_uri": "https://example.invalid/keys"}
            return type(
                "R", (), {"raise_for_status": lambda s: None, "json": lambda s: payload}
            )()

    monkeypatch.setattr(microsoft_auth.httpx, "Client", FakeClient)
    assert validate_token(token, "api://demo", "t1")["tid"] == "t1"
    with pytest.raises(jwt.InvalidTokenError):
        validate_token(token, "api://other", "t1")


def test_file_validation_extraction_and_chunking():
    assert validate_file("a.md", b"# Title\n\nHello world.")[0]
    assert not validate_file("a.exe", b"MZ")[0]
    assert not validate_file("a.pdf", b"not a pdf")[0]
    assert not validate_file("a.txt", b"")[0]
    with pytest.raises(ValueError):
        extract_text("a.pdf", b"%PDF-1.4 broken")
    assert normalize_text("a   b\r\n\r\n\r\n\r\nc") == "a b\n\nc"
    chunks = chunk_text("word " * 50 + ". " + "other " * 50 + ".", chunk_size=60, overlap=10)
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks))) and len(chunks) == 2


def test_reciprocal_rank_fusion_prefers_agreement():
    a, b, c = (type("Chunk", (), {"id": i})() for i in (1, 2, 3))
    fused = reciprocal_rank_fusion([(a, None), (b, None)], [(b, None), (c, None)], limit=2)
    assert [row[0].id for row in fused] == [2, 1]
