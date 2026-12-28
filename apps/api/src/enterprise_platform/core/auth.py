"""Authentication adapters for the Enterprise AI Platform.

Supports three operating modes:
1. DEMO — Local synthetic identities (default for development).
2. MOCK — Contract-faithful mocked Microsoft integrations for testing.
3. ENTRA — Real Microsoft Entra ID authentication and token validation.
"""

from __future__ import annotations

import os
from typing import Any

import jwt  # PyJWT for token validation error handling
from fastapi import HTTPException, Request

from enterprise_platform.core.config import get_settings
from enterprise_platform.core.microsoft_auth import (
    AUTH_MODE_DEMO,
    AUTH_MODE_ENTRA,
    AUTH_MODE_MOCK,
    validate_token,
)

# ─── Mode helpers ───────────────────────────────────────────────────

def get_auth_mode() -> str:
    """Return the currently active authentication mode.

    Priority:
    1. APP_AUTH_MODE environment variable
    2. DEFAULT_AUTH_MODE
    """
    env_mode = os.getenv("APP_AUTH_MODE")
    if env_mode and env_mode.upper() in {AUTH_MODE_ENTRA, AUTH_MODE_DEMO, AUTH_MODE_MOCK}:
        return env_mode.upper()
    return DEFAULT_AUTH_MODE.upper()


def is_entra_mode() -> bool:
    """Check if ENTRA mode is active."""
    return get_auth_mode().upper() == AUTH_MODE_ENTRA


def is_demo_mode() -> bool:
    """Check if DEMO mode is active."""
    return get_auth_mode().upper() == AUTH_MODE_DEMO


def is_mock_mode() -> bool:
    """Check if MOCK mode is active."""
    return get_auth_mode().upper() == AUTH_MODE_MOCK

# ─── Default mode ────────────────────────────────────────────────────

DEFAULT_AUTH_MODE = "demo"

# ─── Token extraction ────────────────────────────────────────────────

def _extract_token_from_request(request: Request) -> str | None:
    """Extract the Microsoft access token from the Authorization header.

    Returns the token string, or None if not present or malformed.
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    return auth_header[len("Bearer "):]


# ─── User principal ──────────────────────────────────────────────────

async def get_current_user(request: Request) -> dict[str, Any]:
    """Return the authenticated user principal.

    Operating mode behaviour:

    **ENTRA mode**:
    - Requires a valid Microsoft Entra access token in the Authorization header
    - Validates signature, audience, issuer, tenant, object ID
    - Maps Microsoft principal to internal platform user/tenant
    - Raises HTTP 401 if token is invalid, expired, or from unrecognized tenant

    **DEMO mode**:
    - No token required
    - Returns synthetic demo user principal
    - Used for development and recruitment demonstrations

    **MOCK mode**:
    - No valid Microsoft token required
    - Returns a mock principal for contract testing
    - Must be explicitly activated; never a silent fallback for ENTRA failures

    Raises
    ------
    HTTPException
        401 if no valid authentication can be established in ENTRA mode.
    """
    mode = get_auth_mode()

    # ─── ENTRA mode: validate Microsoft token ──────────────────────
    if mode == AUTH_MODE_ENTRA:
        token = _extract_token_from_request(request)
        if not token:
            raise HTTPException(
                status_code=401,
                detail="Microsoft Entra access token required",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get configuration from settings
        settings = get_settings()
        audience = getattr(settings, "MICROSOFT_AUDIENCE", "enterprise-ai-platform")
        tenant_id = getattr(settings, "MICROSOFT_TENANT_ID", "")

        # Allow list of tenants (optional)
        allowed_tenants = getattr(settings, "MICROSOFT_ALLOWED_TENANTS", None)

        try:
            claims = validate_token(
                token=token,
                configured_audience=audience,
                tenant_id=tenant_id,
                allowed_tenants=allowed_tenants,
            )
        except jwt.InvalidTokenError as e:
            raise HTTPException(
                status_code=401,
                detail=f"Invalid Microsoft Entra access token: {e!s}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except (jwt.InvalidTokenError, Exception) as e:
            # Generic error — do not fall back silently
            raise HTTPException(
                status_code=401,
                detail=f"Authentication error: {e!s}",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Map Microsoft principal to internal platform user/tenant
        user_id = int(claims.get("oid", "1"))  # object ID as user identifier
        tenant = claims.get("tid", tenant_id).lower()

        # Build the platform principal
        user_principal: dict[str, Any] = {
            "user_id": user_id,
            "tenant_id": tenant,
            "is_authenticated": True,
            "identity_provider": "Microsoft Entra ID",
            "external_user_id": claims.get("oid", ""),
            "auth_mode": "ENTRA",
            "raw_claims": {
                "iss": claims.get("iss"),
                "aud": claims.get("aud"),
                "tid": claims.get("tid"),
                "oid": claims.get("oid"),
                "scp": claims.get("scp", ""),
                "roles": claims.get("roles", []),
            },
        }

        # Add role information if present
        roles = claims.get("roles", [])
        if roles:
            user_principal["roles"] = [str(r) for r in roles]
        else:
            # fallback: check scp (delegated permissions)
            scp = claims.get("scp", "")
            if scp:
                user_principal["roles"] = [scp]

        return user_principal

    # ─── DEMO mode: synthetic identity ─────────────────────────────
    if mode == AUTH_MODE_DEMO:
        return {
            "user_id": 1,
            "tenant_id": "1",
            "is_authenticated": True,
            "identity_provider": "Demo Synthetic",
            "external_user_id": "demo-user",
            "auth_mode": "DEMO",
            "roles": ["user"],
        }

    # ─── MOCK mode: mocked principal ───────────────────────────────
    if mode == AUTH_MODE_MOCK:
        return {
            "user_id": -1,
            "tenant_id": "mock",
            "is_authenticated": True,
            "identity_provider": "Mock Microsoft",
            "external_user_id": "mock-user",
            "auth_mode": "MOCK",
            "roles": ["user"],
        }

    # ─── Fallback (should not be reached) ──────────────────────────
    return {
        "user_id": 1,
        "tenant_id": "1",
        "is_authenticated": True,
        "identity_provider": "Unknown",
        "external_user_id": "unknown",
        "auth_mode": "UNKNOWN",
        "roles": ["user"],
    }


# ─── Convenience: get current tenant ─────────────────────────────────

async def get_current_tenant(request: Request) -> str:
    """Return the current authenticated tenant ID.

    Returns the tenant string from the user principal,
    or "demo" / "mock" if in respective mode.
    """
    user = await get_current_user(request=request)
    return user.get("tenant_id", "unknown")


# ─── Role checking dependencies ──────────────────────────────────────

def require_role(*allowed_roles: str):
    """Dependency factory that requires one of the allowed roles.

    Usage:
        @app.get("/admin")
        async def admin(request: Request, user=Depends(require_role("admin")))
    """

    async def role_checker(
        request: Request,
        user: dict[str, Any] = Depends(get_current_user),
    ) -> dict[str, Any]:
        user_roles = user.get("roles", [])
        # Normalize to strings for comparison
        user_roles_str = [str(r).lower() for r in user_roles]
        for role in allowed_roles:
            if role.lower() in user_roles_str:
                return user
        # Role not found — deny
        raise HTTPException(
            status_code=403,
            detail=f"Required one of: {', '.join(allowed_roles)}",
        )

    return role_checker


def is_admin_user(user: dict[str, Any]) -> bool:
    """Check if the authenticated user has administrator role."""
    user_roles = user.get("roles", [])
    return any("admin" in str(r).lower() for r in user_roles)


def is_reader_user(user: dict[str, Any]) -> bool:
    """Check if the authenticated user has reader role."""
    user_roles = user.get("roles", [])
    return any("reader" in str(r).lower() or "viewer" in str(r).lower() for r in user_roles)


def is_owner_tenant(user: dict[str, Any], tenant_id: str) -> bool:
    """Check if the user is in the specified tenant."""
    return user.get("tenant_id", "").lower() == str(tenant_id).lower()


# ─── Backward-compatible alias ───────────────────────────────────────

get_current_active_user = get_current_user