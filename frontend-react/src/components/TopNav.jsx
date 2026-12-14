import React from "react";
import { HomeIcon, ChatIcon } from "./EmIcons.jsx";

export default function TopNav({ view, onNavigate, onAskAi, onGetStarted, isAuthenticated }) {
  return (
    <nav className="em-nav">
      <div className="em-brand">
        <span className="em-brand-mark">
          <HomeIcon size={16} />
        </span>
        EstateMind
      </div>

      <div className="em-nav-links">
        <button
          className={`em-nav-link ${view === "browse" ? "active" : ""}`}
          onClick={() => onNavigate("browse")}
          type="button"
        >
          Browse
        </button>
        <button
          className={`em-nav-link ${view === "chat" ? "active" : ""}`}
          onClick={() => onNavigate("chat")}
          type="button"
        >
          Chat
        </button>
      </div>

      <div className="em-nav-right">
        <button className="em-ask-ai" onClick={onAskAi} type="button">
          <ChatIcon size={16} /> Ask AI
        </button>
        <button className="em-btn em-btn-primary" onClick={onGetStarted} type="button">
          {isAuthenticated ? "Get started" : "Get started"}
        </button>
      </div>
    </nav>
  );
}
