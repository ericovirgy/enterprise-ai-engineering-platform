import React, { useEffect } from "react";

function App() {
  // Read mode from local storage as a simple placeholder
  const storedMode = typeof window !== "undefined"
    ? localStorage.getItem("auth_mode")
    : null;

  const modeMap: Record<string, string> = {
    DEMO: "DEMO",
    MOCK: "MOCK",
    ENTRA: "ENTRA",
    AUTO: "AUTO",
  };

  const mode = storedMode ? modeMap[storedMode] : "AUTO";

  // Effect: on mount, set mode
  useEffect(() => {
    if (storedMode) {
      localStorage.setItem("auth_mode", storedMode);
    }
    console.log("Auth mode:", mode);
  }, [storedMode]);

  return (
    <div>
      {/* Mode indicator */}
      <div
        style={{
          padding: 4,
          margin: 4,
          borderRadius: 4,
          color: mode === "ENTRA" ? "white" : mode === "MOCK" ? "orange" : "black",
          backgroundColor:
            mode === "ENTRA"
              ? "darken-1"
            : mode === "MOCK"
              ? "amber.lighten-2"
              : undefined,
        }}
      >
        <span>Mode: {mode}</span>
      </div>

      {/* Login / Logout */}
      {storedMode === "ENTRA" ? (
        <button onClick={() => localStorage.removeItem("auth_mode")}>
          Sign out
        </button>
      ) : storedMode === "AUTO" ? (
        <button onClick={() => console.log("Login clicked")}>Sign in with Microsoft</button>
      ) : null}

      {/* Application navigation (preserve existing + Governance Center) */}
      <div>
        <a href="/">Dashboard</a>
        <a href="/agent-lab">Agent Lab</a>
        <a href="/agent-runs">Agent Runs</a>
        <a href="/approval-inbox">Approval Inbox</a>
        <a href="/tool-registry">Tool Registry</a>
        <a href="/security-policies">Security Policies</a>
        <a href="/governance-overview">Governance Center</a>
      </div>
    </div>
  );
}

export default App;