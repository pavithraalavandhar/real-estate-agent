import React, { useCallback, useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { useAuth0 } from "@auth0/auth0-react";
import Sidebar from "./components/Sidebar.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import LoginScreen from "./components/LoginScreen.jsx";
import TopNav from "./components/TopNav.jsx";
import BrowsePage from "./components/BrowsePage.jsx";
import { postChat } from "./api/client.js";
import "./styles/app.css";
import "./styles/estatemind.css";

const AUTH_ENABLED = (import.meta.env.VITE_AUTH_ENABLED ?? "true") !== "false";

export default function App() {
  // Safe: AUTH_ENABLED is a build-time constant, so this hook is always
  // called (or never called) consistently across this component's lifetime.
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const auth = AUTH_ENABLED ? useAuth0() : null;

  const [view, setView] = useState("browse");
  const [sessionId, setSessionId] = useState(() => uuidv4());
  const [messages, setMessages] = useState([]);
  const [sessionState, setSessionState] = useState(null);
  const [isSending, setIsSending] = useState(false);

  const getToken = useCallback(async () => {
    if (!AUTH_ENABLED || !auth) return null;
    try {
      return await auth.getAccessTokenSilently();
    } catch (e) {
      return null;
    }
  }, [auth]);

  const handleNewSession = () => {
    setSessionId(uuidv4());
    setMessages([]);
    setSessionState(null);
  };

  const handleSend = async (text) => {
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setIsSending(true);
    try {
      const token = await getToken();
      const result = await postChat(token, sessionId, text);
      setSessionState(result.session_state || null);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: result.reply,
          properties: result.properties || [],
          rental_listings: result.rental_listings || [],
          map_data: result.map_data || null,
        },
      ]);
    } catch (err) {
      const isTimeout = err.code === "ECONNABORTED";
      const detail = isTimeout
        ? "That search is taking longer than expected. Please try again in a moment."
        : err?.response?.data?.detail || "Something went wrong sending that. Please try again.";
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: detail },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleGetStarted = () => {
    if (AUTH_ENABLED && auth && !auth.isAuthenticated) {
      auth.loginWithRedirect();
      return;
    }
    setView("chat");
  };

  const chatGated = AUTH_ENABLED && view === "chat" && !auth?.isAuthenticated;

  return (
    <div className="em-root">
      <TopNav
        view={view}
        onNavigate={setView}
        onAskAi={() => setView("chat")}
        onGetStarted={handleGetStarted}
        isAuthenticated={!AUTH_ENABLED || !!auth?.isAuthenticated}
      />

      {view === "browse" && <BrowsePage />}

      {view === "chat" &&
        (AUTH_ENABLED && auth?.isLoading ? (
          <div className="full-page-loading">Loading…</div>
        ) : chatGated ? (
          <LoginScreen />
        ) : (
          <div className="em-chat-shell">
            <Sidebar sessionId={sessionId} onNewSession={handleNewSession} sessionState={sessionState} />
            <ChatWindow messages={messages} onSend={handleSend} isSending={isSending} />
          </div>
        ))}
    </div>
  );
}
