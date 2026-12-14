import React from "react";
import { useAuth0 } from "@auth0/auth0-react";
import { PinGlyph } from "./Icons.jsx";

export default function LoginScreen() {
  const { loginWithRedirect, isLoading, error } = useAuth0();

  return (
    <div className="login-screen">
      <div className="login-card">
        <div className="login-mark">
          <PinGlyph size={32} color="var(--marigold)" />
        </div>
        <h1 className="login-title">EstateMind</h1>
        <p className="login-subtitle">Sign in to find your next home.</p>
        {error && <p className="login-error">Login error: {error.message}</p>}
        <button className="btn btn-primary btn-full" onClick={() => loginWithRedirect()} disabled={isLoading}>
          {isLoading ? "Loading…" : "Log in with Auth0"}
        </button>
      </div>
    </div>
  );
}
