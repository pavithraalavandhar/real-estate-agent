import React, { useEffect, useRef, useState } from "react";
import MessageBubble from "./MessageBubble.jsx";

const PLACEHOLDER = "e.g. I want to rent a 2BHK under ₹25,000/month in Whitefield, Bangalore near good schools";

export default function ChatWindow({ messages, onSend, isSending }) {
  const [draft, setDraft] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isSending]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text || isSending) return;
    onSend(text);
    setDraft("");
  };

  return (
    <div className="chat-window">
      <div className="chat-header">
        <div>
          <div className="chat-title">Find your next home</div>
          <div className="chat-subtitle">
            Tell me your budget, area, family size, commute, and must-haves — I'll find matching
            rentals and show them on a map.
          </div>
        </div>
      </div>

      <div className="chat-scroll" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="empty-state">
            <PinPlaceholder />
            <p>Start the conversation below. Try something like:</p>
            <p className="empty-example mono">"{PLACEHOLDER}"</p>
          </div>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}
        {isSending && (
          <div className="msg-row msg-row-assistant">
            <div className="msg-avatar msg-avatar-thinking" />
            <div className="msg-bubble msg-bubble-assistant msg-bubble-thinking">
              <span className="dot" />
              <span className="dot" />
              <span className="dot" />
            </div>
          </div>
        )}
      </div>

      <form className="chat-input-bar" onSubmit={handleSubmit}>
        <input
          className="chat-input"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={PLACEHOLDER}
          disabled={isSending}
        />
        <button className="btn btn-primary" type="submit" disabled={isSending || !draft.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}

function PinPlaceholder() {
  return (
    <div className="empty-pin">
      📍
    </div>
  );
}
