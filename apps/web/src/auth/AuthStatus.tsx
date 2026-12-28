import React from "react";

/* Auth Status
 *
 * Displays the current authentication mode and user identity.
 * Used in the application shell header.
 */

export const AuthStatus: React.FC = () => {
  // Read mode from local storage or session storage as a simple
  // placeholder — in a full implementation, this would read from
  // the MSAL context or backend status endpoint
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

  const modeColors: Record<string, string> = {
    DEMO: "black",
    MOCK: "orange",
    ENTRA: "white",
    AUTO: "darkgray",
  };

  const modeBgcolors: Record<string, string | undefined> = {
    DEMO: undefined,
    MOCK: "amber.lighten-2",
    ENTRA: "darken-1",
    AUTO: undefined,
  };

  const style: React.CSSProperties = {
    padding: 4,
    margin: 4,
    borderRadius: 4,
    color: modeColors[mode],
    backgroundColor: modeBgcolors[mode],
  };

  return <div style={style}><span>Mode: {mode}</span></div>;
};