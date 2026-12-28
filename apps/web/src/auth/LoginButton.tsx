import React from "react";

export const LoginButton: React.FC = () => {
  return (
    <button onClick={() => window.location.href = "/auth/callback"}>
      Sign in with Microsoft
    </button>
  );
};