"""
Covers the bug fix in app.agent.agent_factory.run_agent_turn:
if the agent executor raises for any reason (tool timeout, transient LLM
error, etc.), the user must still get a normal 200-style reply with a
friendly, natural-language message -- never a raised exception that would
bubble up as a raw error string to the frontend.
"""
import pytest

from app.agent import agent_factory
from app.agent.memory import session_memory


class _ExplodingExecutor:
    """Stands in for AgentExecutor.invoke raising (timeout, API error, etc.)."""

    def invoke(self, *args, **kwargs):
        raise TimeoutError("simulated tool timeout")


class _WorkingExecutor:
    """Stands in for a normal successful AgentExecutor.invoke call."""

    def invoke(self, *args, **kwargs):
        return {"output": "Here are some 2BHK options near Kondapur.", "intermediate_steps": []}


@pytest.fixture(autouse=True)
def _clean_session():
    session_id = "test-session-fallback"
    session_memory.delete(session_id)
    yield session_id
    session_memory.delete(session_id)


def test_run_agent_turn_falls_back_to_friendly_reply_on_exception(monkeypatch, _clean_session):
    session_id = _clean_session
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _ExplodingExecutor())
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "help me with 2bhk around kondapur hyderabad")

    # Must not raise -- and must not contain raw exception text/class names.
    assert "reply" in result
    assert "TimeoutError" not in result["reply"]
    assert "simulated tool timeout" not in result["reply"]
    assert len(result["reply"]) > 0

    # Structured fields must degrade to safe empty defaults, not crash the caller.
    assert result["properties"] == []
    assert result["rental_listings"] == []
    assert result["map_data"] is None

    # The turn should still be recorded so conversation/session state isn't lost.
    state = session_memory.get(session_id)
    history = state["conversation_history"]
    assert history[-2] == {"role": "user", "content": "help me with 2bhk around kondapur hyderabad"}
    assert history[-1]["role"] == "assistant"
    assert history[-1]["content"] == result["reply"]


def test_run_agent_turn_returns_normal_reply_when_executor_succeeds(monkeypatch, _clean_session):
    session_id = _clean_session
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _WorkingExecutor())
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "hi")

    assert result["reply"] == "Here are some 2BHK options near Kondapur."
    assert result["properties"] == []
    assert result["rental_listings"] == []
