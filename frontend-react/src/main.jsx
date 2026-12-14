import React from "react";
import ReactDOM from "react-dom/client";
import "leaflet/dist/leaflet.css";
import "./styles/tokens.css";
import App from "./App.jsx";
import Auth0ProviderWithConfig from "./auth/Auth0ProviderWithConfig.jsx";

const AUTH_ENABLED = (import.meta.env.VITE_AUTH_ENABLED ?? "true") !== "false";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    {AUTH_ENABLED ? (
      <Auth0ProviderWithConfig>
        <App />
      </Auth0ProviderWithConfig>
    ) : (
      <App />
    )}
  </React.StrictMode>
);
