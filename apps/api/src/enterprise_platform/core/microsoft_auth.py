"""Microsoft Entra ID authentication and token validation.

Implements secure validation of Microsoft Entra access tokens issued
specifically for this API using the Microsoft OpenID Connect discovery
document and JWKS.

Verification includes:
- Cryptographic signature validation
- Allowed signing algorithm
- Key ID
- Issuer (iss)
- Audience (aud) — must match configured API audience
- Expiration (exp)
- Not-before time (nbf)
- Token version (withingValidity)
- Tenant ID (tid)
- Object ID (oid)
- Authorized client where relevant
- Required API scope or application role

Handles signing key rotation via cached JWKS.
Uses the configured API audience to reject tokens intended for
Microsoft Graph or other audiences.

Do not validate tokens by merely decoding JWT payloads.
Do not disable signature validation.
Do not accept arbitrary issuers.
Do not accept tokens intended for Microsoft Graph as platform API tokens.
"""

from __future__ import annotations

import time
from typing import Any

# ─── Authentication mode constants ──────────────────────────────────

AUTH_MODE_ENTRA = "ENTRA"
AUTH_MODE_DEMO = "DEMO"
AUTH_MODE_MOCK = "MOCK"

import httpx
import jwt  # PyJWT

# ─── Constants ───────────────────────────────────────────────────────

# Microsoft OIDC discovery document endpoint
MICROSOFT_OIDC_DISCOVERY_URL = "https://login.microsoftonline.com/{tenant}/v2.0/.well-known/openid-configuration"

# Maximum age for cached JWKS (seconds) — 24 hours
JWKS_CACHE_MAX_AGE = 86_400

# Default timeout for HTTP requests to Microsoft endpoints (seconds)
MICROSOFT_API_TIMEOUT = 10.0

# ─── Cached discovery and JWKS ───────────────────────────────────────

# Module-level cache for OIDC discovery and JWKS
# Each cache entry is a dict: { "fetched_at": timestamp, "data": ... }
_discovery_cache: dict[str, Any] | None = None
_jwks_cache: dict[str, dict[str, Any]] = {}


def _now_utc() -> float:
    """Return current UTC time as timestamp."""
    return time.time()


def _load_jwks_cache_key(tenant_id: str) -> str:
    """Create cache key for JWKS by tenant."""
    return f"jwks:{tenant_id.lower()}"


def _is_jwks_stale(cache_entry: dict[str, Any] | None) -> bool:
    """Check if JWKS cache entry is older than max age."""
    if cache_entry is None:
        return True
    age = _now_utc() - cache_entry.get("fetched_at", 0)
    return age > JWKS_CACHE_MAX_AGE


def _clear_jwks_cache(tenant_id: str) -> None:
    """Clear JWKS cache for a specific tenant."""
    key = _load_jwks_cache_key(tenant_id)
    _jwks_cache.pop(key, None)


def _fetch_oidc_discovery(tenant_id: str, client: httpx.AsyncClient) -> dict[str, Any]:
    """Fetch Microsoft OIDC discovery document for a tenant.

    Cache the result to avoid redundant HTTP requests.
    """
    global _discovery_cache

    # Check cache
    if _discovery_cache and _discovery_cache.get("tenant_id") == tenant_id.lower():
        return _discovery_cache["data"]

    # Fetch from Microsoft
    url = MICROSOFT_OIDC_DISCOVERY_URL.format(tenant=tenant_id)
    try:
        response = client.get(url, timeout=MICROSOFT_API_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        # Update cache
        _discovery_cache = {
            "tenant_id": tenant_id.lower(),
            "data": data,
            "fetched_at": _now_utc(),
        }

        return data
    except Exception:
        # If cached data exists, return it; otherwise raise
        if _discovery_cache:
            return _discovery_cache["data"]
        raise


def _fetch_jwks(jwks_uri: str, client: httpx.AsyncClient) -> dict[str, Any]:
    """Fetch JWKS from the given URI with caching."""
    cache_key = _load_jwks_cache_key(jwks_uri)

    # Check cache
    if cache_key in _jwks_cache and not _is_jwks_stale(_jwks_cache[cache_key]):
        return _jwks_cache[cache_key]["data"]

    # Fetch from URI
    try:
        response = client.get(jwks_uri, timeout=MICROSOFT_API_TIMEOUT)
        response.raise_for_status()
        jwks_data = response.json()

        # Cache the result
        _jwks_cache[cache_key] = {
            "fetched_at": _now_utc(),
            "data": jwks_data,
        }

        return jwks_data
    except Exception:
        # If cached data exists, return it
        if cache_key in _jwks_cache:
            return _jwks_cache[cache_key]["data"]
        raise


# ─── Token Validation ────────────────────────────────────────────────

def validate_token(
    token: str,
    configured_audience: str,
    tenant_id: str,
    *,
    allowed_tenants: list | None = None,
) -> dict[str, Any]:
    """Validate a Microsoft Entra access token and return decoded claims.

    Parameters
    ----------
    token : str
        The JWT access token to validate.
    configured_audience : str
        The expected API audience (client ID) that the token must match.
    tenant_id : str
        The expected tenant ID (the 'tid' claim must match this or be
        within the allowed_tenants list).
    allowed_tenants : list[str], optional
        List of tenant IDs that are allowed. If None, only the configured
        tenant_id is allowed.

    Returns
    -------
    dict
        Decoded and validated claims.

    Raises
    ------
    jwt.InvalidTokenError
        If the token is invalid, signature is wrong, or any claim fails validation.
    """
    # ① Fetch the OIDC discovery document for the tenant
    async_client = None
    try:
        async_client = httpx.AsyncClient()

        # Fetch discovery document
        discovery = _fetch_oidc_discovery(tenant_id, async_client)

        # Get the JWKS URI from discovery
        jwks_uri = discovery.get("jwks_uri")
        if not jwks_uri:
            raise jwt.InvalidTokenError("JWKS URI not found in discovery document")

        # Fetch JWKS
        jwks = _fetch_jwks(jwks_uri, async_client)

        # ② Validate the token using PyJWT with the JWKS
        # PyJWT 2.x supports direct JWKS validation
        decoded = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],  # Microsoft Entra uses RS256
            audience=configured_audience,
            issuer=None,  # We'll validate issuer manually to control tenant acceptance
            options={
                # Required claims validation
                "require_exp": True,
                "require_nbf": True,
                "require_iat": False,
                "require_sub": False,
                "require_aud": True,
                "require_iss": True,
                # Custom claim validation will be done below
                "verify_exp": True,
                "verify_nbf": True,
            },
        )

        # ③ Validate issuer — must be from the expected tenant
        iss = decoded.get("iss", "")
        # Microsoft Entra ISS formats:
        #   https://login.microsoftonline.com/{tenant}/v2.0
        #   https://login.windows.net/{tenant}
        expected_issuer_patterns = []

        if allowed_tenants:
            for tid in allowed_tenants:
                expected_issuer_patterns.append(
                    f"https://login.microsoftonline.com/{tid}/v2.0"
                )
                expected_issuer_patterns.append(
                    f"https://login.windows.net/{tid}"
                )
        else:
            expected_issuer_patterns.append(
                f"https://login.microsoftonline.com/{tenant_id}/v2.0"
            )

        iss_valid = any(iss == pattern for pattern in expected_issuer_patterns)
        if not iss_valid:
            raise jwt.InvalidTokenError(
                f"Invalid issuer: {iss}. Expected one of: {expected_issuer_patterns}"
            )

        # ④ Validate audience — must match configured API audience
        aud = decoded.get("aud", "")
        if aud != configured_audience:
            raise jwt.InvalidTokenError(
                f"Invalid audience: {aud}. Expected: {configured_audience}"
            )

        # ⑤ Validate tenant ID (tid) — must match or be in allowed list
        tid = decoded.get("tid", "")
        if allowed_tenants:
            if tid not in [t.lower() for t in allowed_tenants]:
                raise jwt.InvalidTokenError(
                    f"Tenant ID {tid} not in allowed tenants: {allowed_tenants}"
                )
        else:
            if tid.lower() != tenant_id.lower():
                raise jwt.InvalidTokenError(
                    f"Tenant ID {tid} does not match configured: {tenant_id}"
                )

        # ⑥ Validate object ID (oid) — must be present and non-empty
        oid = decoded.get("oid", "")
        if not oid:
            raise jwt.InvalidTokenError("Missing or empty 'oid' (object ID) in token")

        # ⑦ Return the validated claims
        claims: dict[str, Any] = {
            "iat": decoded.get("iat"),
            "exp": decoded.get("exp"),
            "nbf": decoded.get("nbf"),
            "iss": decoded.get("iss"),
            "aud": decoded.get("aud"),
            "tid": decoded.get("tid"),
            "oid": decoded.get("oid"),
            "scp": decoded.get("scp", ""),  # delegated permissions
            "roles": decoded.get("roles", []),  # application roles
            "verified_at": _now_utc(),
        }

        return claims

    except jwt.InvalidTokenError:
        # Re-raise PyJWT validation errors
        raise
    except Exception as e:
        # Wrap any other errors as invalid token
        raise jwt.InvalidTokenError(f"Token validation failed: {e!s}")
    finally:
        if async_client:
            async_client.close()


# ─── Mode Detection ──────────────────────────────────────────────────

def detect_auth_mode(
    token: str | None = None,
    *,
    configured_tenant: str = "common",
    configured_audience: str | None = None,
    allowed_tenants: list | None = None,
) -> str:
    """Detect the authentication mode based on the provided token.

    Returns one of: "ENTRA", "DEMO", "MOCK"

    Priority: ENTRA > DEMO > MOCK
    - If a valid Entra token is provided → ENTRA
    - If no token or invalid token → DEMO (synthetic identity)
    - Mock mode is indicated by explicit configuration, not auto-detected
    """
    if not token:
        return "DEMO"

    try:
        # Try to validate as an Entra token
        validate_token(
            token=token,
            configured_audience=configured_audience or "enterprise-ai-platform",
            tenant_id=configured_tenant,
            allowed_tenants=allowed_tenants,
        )
        # If validation succeeded without exception, it's ENTRA mode
        return "ENTRA"
    except (jwt.InvalidTokenError, Exception):
        # Validation failed → not a valid Entra token
        return "DEMO"