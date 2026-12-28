"""Authentication adapters.

DEMO/MOCK: fixed synthetic identities, selected with a bearer token. This is NOT
a security mechanism and is refused when ENVIRONMENT=production.

ENTRA: the access token is validated, but no mapping from Entra principals to
platform tenants/users exists yet, so requests are rejected (fail closed).
"""

from __future__ import annotations

from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request

from enterprise_platform.core.config import get_settings
from enterprise_platform.core.microsoft_auth import validate_token

DEMO_IDENTITIES: dict[str, dict[str, Any]] = {
    "demo-operator": {"user_id": 1, "tenant_id": 1, "roles": ["operator"]},
    "demo-approver": {"user_id": 2, "tenant_id": 1, "roles": ["approver"]},
    "demo-admin": {"user_id": 3, "tenant_id": 1, "roles": ["admin"]},
    "demo-other-tenant": {"user_id": 4, "tenant_id": 2, "roles": ["admin"]},
}


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(request: Request) -> dict[str, Any]:
    settings = get_settings()
    mode = settings.APP_AUTH_MODE.upper()
    header = request.headers.get("Authorization", "")
    token = header.removeprefix("Bearer ") if header.startswith("Bearer ") else None

    if mode in {"DEMO", "MOCK"}:
        if settings.ENVIRONMENT.lower() == "production":
            raise _unauthorized("Synthetic identities are disabled in production")
        if header and token not in DEMO_IDENTITIES:
            raise _unauthorized("Unknown demo identity")
        return {**DEMO_IDENTITIES[token or "demo-operator"], "auth_mode": mode}

    if mode == "ENTRA":
        if not token:
            raise _unauthorized("Microsoft Entra access token required")
        if not (settings.MICROSOFT_TENANT_ID and settings.MICROSOFT_AUDIENCE):
            raise _unauthorized("Microsoft Entra is not configured")
        try:
            validate_token(token, settings.MICROSOFT_AUDIENCE, settings.MICROSOFT_TENANT_ID)
        except jwt.InvalidTokenError:
            raise _unauthorized("Invalid Microsoft Entra access token") from None
        raise HTTPException(403, "No platform tenant mapping exists for this Entra principal")

    raise _unauthorized("Unknown authentication mode")


def require_role(*allowed: str):
    """Dependency factory: the principal needs one of the roles (admin always passes)."""

    def checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if "admin" in user["roles"] or set(allowed) & set(user["roles"]):
            return user
        raise HTTPException(403, f"Requires one of: {', '.join(allowed)}")

    return checker
