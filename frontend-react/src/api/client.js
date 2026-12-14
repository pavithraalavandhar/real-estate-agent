import axios from "axios";

const BASE_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

function authHeaders(token) {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function postChat(token, sessionId, message) {
  const res = await axios.post(
    `${BASE_URL}/chat`,
    { session_id: sessionId, message },
    // 90s: gives the backend's parallel rental-listing lookups (now capped at ~20s
    // per site) plus multiple LLM round trips enough headroom to finish and return
    // a real reply, instead of the browser aborting the request first.
    { headers: authHeaders(token), timeout: 90000 }
  );
  return res.data;
}

export async function getSession(token, sessionId) {
  const res = await axios.get(`${BASE_URL}/session/${sessionId}`, {
    headers: authHeaders(token),
  });
  return res.data;
}

export async function resetSession(token, sessionId) {
  const res = await axios.delete(`${BASE_URL}/session/${sessionId}`, {
    headers: authHeaders(token),
  });
  return res.data;
}
