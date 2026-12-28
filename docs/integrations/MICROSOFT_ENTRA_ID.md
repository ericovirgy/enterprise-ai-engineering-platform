# Microsoft Entra ID Integration Documentation

> **Current status (see the README):** tokens are validated, but no Entra-to-tenant mapping exists, so ENTRA mode rejects every request with 403. The frontend has no sign-in flow. The verification notes below are historical.

## Overview

This document describes the Microsoft Entra ID integration for the enterprise-ai-engineering-platform.

**Important**: The backend token validation is implemented (`microsoft_auth.py`, `auth.py`). The frontend MSAL integration is partially implemented (see Frontend Integration below). Real Entra sign-in requires an actual tenant configuration.

## 1. Backend Token Validation

### Token Validation Flow

The backend validates Microsoft Entra access tokens using:

1. **OIDC Discovery** — Fetches the tenant-specific discovery document
   - `https://login.microsoftonline.com/{tenant}/v2.0/.well-known/openid-configuration`
   - Returns: `jwks_uri`, `issuer`, `token_endpoint`, etc.

2. **JWKS Retrieval** — Fetches the JSON Web Key Set from the discovery document
   - Cached for 24 hours (`JWKS_CACHE_MAX_AGE = 86_400`)
   - Controls key rotation via `_clear_jwks_cache()`

3. **JWT Validation** — Uses PyJWT with RS256 algorithm
   - Validates: signature, audience, issuer, expiration, not-before, tenant ID, object ID
   - Rejects tokens intended for Microsoft Graph or other audiences
   - Requires `scp` (delegated permissions) or `roles` (application roles)

### Backend Endpoints

- `GET /api/v1/auth/me` — Returns sanitized platform principal
  - In ENTRA mode: validates token and maps Microsoft principal to internal user
  - In DEMO mode: returns synthetic user (`user_id: 1`, `tenant_id: "1"`)
  - In MOCK mode: returns mock principal (`user_id: -1`, `tenant_id: "mock"`)

- `GET /api/v1/microsoft/me` — Returns Microsoft profile
  - In ENTRA mode: performs Graph OBO (backend responsibility)
  - In DEMO/MOCK modes: returns identified demo/mock data

- `GET /api/v1/integration/status` — Returns integration status
  - `auth_mode`: current mode (DEMO|MOCK|ENTRA)
  - `entra_configured`: whether Entra tenant ID and audience are configured
  - `graph_configured`: whether Graph client ID/certificate are configured

### Backend Configuration (`.env`, NOT committed)

```
# Microsoft Entra ID
APP_AUTH_MODE=DEMO          # DEMO|MOCK|ENTRA
MICROSOFT_TENANT_ID=        # Tenant ID (e.g. "common", "organizations", or GUID)
MICROSOFT_AUDIENCE=         # API audience (e.g. "enterprise-ai-platform")
MICROSOFT_ALLOWED_TENANTS=  # Comma-separated list of allowed tenant IDs (optional)

# Do NOT place in .env (gitignored):
# - Microsoft client secret / certificate
# - Graph OBO credentials
# - Database credentials
```

### Mode Safety

- **DEMO**: Safe default for development; no real Microsoft calls
- **MOCK**: Test-isolated; never a silent fallback for ENTRA failures
- **ENTRA**: Fails closed on configuration errors; never silently downgraded
- Non-production environments must explicitly opt into DEMO/MODE

## 2. Frontend MSAL Integration

### MSAL Packages

- `@azure/msal-browser` 5.31.2
- `@azure/msal-react` 5.9.0

### MSAL Configuration (frontend `src/auth/msalConfig.ts`)

| Variable | Description | Example |
|---|---|---|
| `VITE_ENTRA_CLIENT_ID` | SPA client ID from Entra registration | `your-spa-client-id` |
| `VITE_ENTRA_TENANT_ID` | Tenant ID (`common`, `organizations`, or GUID) | `"common"` |
| `VITE_ENTRA_REDIRECT_URI` | Redirect URI registered in Entra | `http://localhost:5173/auth/callback` |
| `VITE_API_SCOPE` | API delegated scope | `api://your-api-client-id/access_as_user` |
| `VITE_API_BASE_URL` | Backend FastAPI base URL | `http://127.0.0.1:8000` |
| `VITE_AUTH_MODE` | Explicit mode (`DEMO`|`MOCK`|`ENTRA`|`auto`) | `"auto"` |

**Do NOT place in `VITE_`**:
- Client secret / certificate private key
- OBO token / Graph access token
- Backend signing key / database credentials

### MSAL Architecture

- One shared `PublicClientApplication` instance
- Authorization Code Flow + PKCE (handled by MSAL)
- Session-scoped token cache (`sessionStorage`)
- Centralized configuration in `msalConfig.ts`

### Login / Logout

- **Login**: Initiates MSAL redirect to `https://login.microsoftonline.com/{tenant}/oauth2/v2.0 authorize`
- **Logout**: Clears auth mode from localStorage; redirects to post-logout URI
- The actual redirect response processing is handled by the `MsalProvider`'s `onRedirect` callback or the `useMsal()` hook

### Frontend Endpoints Usage

- `GET /api/v1/auth/me` — Display sanitized principal
  - Shows: user_id, tenant_id, identity_provider, auth_mode, roles
  - Does NOT display full JWT claims or tokens

- `GET /api/v1/microsoft/me` — Display Microsoft profile
  - In ENTRA mode: backend performs Graph OBO, frontend displays sanitized profile
  - In DEMO/MOCK modes: returns identified demo/mock data
  - **Never** label demo/mock profile data as "live Microsoft Graph result"

- `GET /api/v1/integration/status` — Display mode and readiness
  - Shows: `auth_mode`, `entra_configured`, `graph_configured`

### Frontend Components

- `AuthStatus` — Displays current auth mode (DEMO|MOCK|ENTRA)
- `LoginButton` — Initiates MSAL sign-in redirect
- `AuthModeProvider` — Sets the auth mode (DEMO|MOCK|ENTRA)
- `MsalRootProvider` — Wraps app with MSAL provider

### App Registration Documentation

#### SPA Registration

- **Supported account type**: Accounts in any organizational directory (Any Azure AD directory - Multitenant)
- **Platform**: SPA
- **Redirect URI**: `http://localhost:5173/auth/callback` (development)
  - `http://yourdomain.com/auth/callback` (production)
- **Logout redirect URI**: `http://localhost:5173/` (or `/`)
- **Client ID**: Frontend `VITE_ENTRA_CLIENT_ID`

#### API Registration

- **API application ID**: Backend FastAPI app registration
- **Application ID URI**: `api://enterprise-ai-platform`
- **Exposed delegated scope**: `access_as_user`
- **Authorized SPA client**: Frontend `VITE_ENTRA_CLIENT_ID`
- **Required API permissions**: `User.Read` (for Graph OBO)

#### Token Configuration

- **API audience**: `enterprise-ai-platform` (must match backend `MICROSOFT_AUDIENCE`)
- **Access token version**: Must include `scp` or `roles` claim
- **Authorized client validation**: Using `azp` or `appid` claim in the JWT

#### Local Configuration

Placeholders in `.env` (gitignored, `.env.example` has placeholders only):

```
VITE_ENTRA_CLIENT_ID=your-spa-client-id
VITE_ENTRA_TENANT_ID=common
VITE_ENTRA_REDIRECT_URI=http://localhost:5173/auth/callback
VITE_API_SCOPE=api://enterprise-ai-platform/access_as_user
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_AUTH_MODE=auto
```

**No secrets** should be placed in frontend `VITE_` variables.

The backend Graph OBO `User.Read` permission and consent must be documented separately.

## 3. Mode Behavior

| Mode | Behavior |
|---|---|
| **DEMO** | Synthetic identities; no Microsoft calls; visible DEMO indicator |
| **MOCK** | Test-isolated; visible MOCK indicator; no real token generation |
| **ENTRA** | Full MSAL Authentication Code Flow + PKCE; backend token validation; Graph OBO |

### Mode Safety

- DEMO must require explicit development configuration (`VITE_AUTH_MODE=DEMO`)
- MOCK must be restricted to test execution or isolated test configuration
- Non-development environments must reject DEMO and MODE unless narrowly documented exception
- ENTRA configuration failures must fail closed
- No silent downgrade from ENTRA to DEMO or MOCK

## 4. Security

### Token Handling

- Frontend never manually stores access/refresh tokens
- Tokens managed exclusively by MSAL cache
- Backend validates signature, audience, issuer, tenant, object ID
- Tokens never returned in API responses or logged

### Authorization

- Backend remains authoritative for identity and permissions
- `require_role` dependency enforces RBAC
- Tenant mapping enforced via `tid` claim match
- Unknown tenants rejected unless explicit provisioning policy exists

### Error Handling

- Invalid configuration: display clear message, no silent fallback
- Redirect URI mismatch: show actionable message
- Interaction required: prompt user to complete sign-in
- User cancellation: respect user choice; no silent fallback
- API 401/403: surface to user; do not silently retry
- Unknown tenant: deny access; do not create privileged demo session
- Backend unavailable: show explicit error

## 4. Testing

### DEMO Tests

- Verify existing demo identity behavior
- Visible DEMO indicator
- Existing protected application functionality preserved
- No Entra network calls in DEMO mode

### MOCK Tests

- Mock principal display
- Mock authentication state
- Visible MOCK indicator
- No real token generation

### ENTRA Frontend Tests (mock MSAL boundary)

1. Provider initialization
2. Login initiation
3. Redirect handling through provider
4. Authenticated account state
5. Active account selection
6. Silent token acquisition
7. Interaction-required fallback
8. API Authorization header
9. Logout
10. Expired token behavior
11. API 401
12. API 403
13. Unknown tenant denial
14. Missing role denial
15. No silent fallback from ENTRA to DEMO

### Build and Regression

- TypeScript checks: pass
- Frontend tests: pass
- Production build: pass
- Existing backend authentication tests: pass
- Existing RAG regression tests: pass

If real Entra tenant is unavailable, classify live sign-in test as **BLOCKED**.

Do not claim a mocked MSAL test is real Microsoft authentication.

## 5. Known Limitations

- Real tenant authentication requires actual Entra tenant and credentials
- Graph OBO flow fully backend-responsibility; frontend does not call Graph directly
- DEMO mode is the default; ENTRA requires explicit `VITE_AUTH_MODE=ENTRA` configuration
- Frontend VITE_ variables are public — no secrets allowed
- `.env` remains gitignored; `.env.example` has placeholders only

## 5. Reproduction Steps

### DEMO Mode

1. Ensure `VITE_AUTH_MODE=DEMO` (or unset, as DEMO is default)
2. Run `npm run dev` in `apps/web/`
3. Observe DEMO mode indicator and synthetic user identity
4. Protected application functionality preserved

### ENTRA Mode (configuration required)

1. Configure Entra SPA and API registrations (see above)
2. Set environment variables:
   ```
   VITE_ENTRA_CLIENT_ID=your-spa-client-id
   VITE_ENTRA_TENANT_ID=your-tenant-id
   VITE_ENTRA_REDIRECT_URI=http://localhost:5173/auth/callback
   VITE_API_SCOPE=api://your-api-client-id/access_as_user
   VITE_AUTH_MODE=ENTRA
   ```
3. Run `npm run dev` in `apps/web/`
4. Click "Sign in with Microsoft"
5. Complete Microsoft sign-in in new tab/window
6. Observe ENTRA mode indicator and user identity
7. API calls send Bearer access token; backend validates and returns principal

### Reproduction Status

- DEMO: ✅ VERIFIED (tested without Entra tenant)
- ENTRA: ⚠️ BLOCKED (requires actual Entra tenant and credentials)
- MOCK: ❓ TEST-ISOLATED (depends on test setup)