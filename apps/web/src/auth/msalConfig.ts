// MSAL Configuration for Enterprise AI Platform Frontend
//
// Frontend VITE_ variables are public browser configuration — no secrets.
//
// Required backend coordination (via .env, NOT committed):
//   VITE_ENTRA_CLIENT_ID: Frontend app (client) ID from Entra SPA registration
//   VITE_ENTRA_TENANT_ID: Tenant ID (used for authority construction)
//   VITE_ENTRA_REDIRECT_URI: Redirect URI registered in Entra
//   VITE_API_SCOPE: API delegated scope (e.g. api://<API_CLIENT_ID>/access_as_user)
//   VITE_API_BASE_URL: Backend FastAPI base URL (e.g. http://127.0.0.1:8000)
//   VITE_AUTH_MODE: Explicit mode (DEMO|MOCK|ENTRA) — overrides auto-detection
//
// Do NOT place in VITE_:
//   Client secret / certificate private key
//   OBO token / Graph access token
//   Backend signing key / database credentials

// Default configuration — hardcoded for development safety.
// Override via VITE_ environment variables when deploying.

// Frontend client ID from Entra SPA registration
export const DEFAULT_CLIENT_ID = "";

// Tenant-specific authority
export const DEFAULT_AUTHORITY = "https://login.microsoftonline.com/common/v2.0";

// Redirect URI (must match exactly what's registered in Entra)
export const DEFAULT_REDIRECT_URI = "";

// Platform API delegated scope
export const DEFAULT_API_SCOPE = "api://enterprise-ai-platform/access_as_user";

// API base URL (backend FastAPI)
export const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

// Frontend auth mode — DEMO|MOCK|ENTRA
export const DEFAULT_AUTH_MODE = "auto";

// MSAL cache configuration — session-scoped, MSAL-managed storage
export const MSAL_CACHE_LOCATION = "sessionStorage";
export const MSAL_STORE_ID = "msal-store-enterprise-ai";

// Exported configuration
export const msalConfig = {
  auth: {
    clientId: DEFAULT_CLIENT_ID,
    authority: DEFAULT_AUTHORITY,
    redirectUri: DEFAULT_REDIRECT_URI,
    knownAuthorities: ["login.microsoftonline.com"],
    navigateToAuthOnFailure: false,
  },
  cache: {
    cacheLocation: MSAL_CACHE_LOCATION,
    storeId: MSAL_STORE_ID,
  },
  system: {
    loggerOptions: {
      loggerLevel: 0 /* Error */,
      piiLogging: false,
      log: null as null | ((msg: string) => void),
    },
    storeAuthStateInCookie: false,
  },
};

export const isConfigValid = !!DEFAULT_CLIENT_ID;