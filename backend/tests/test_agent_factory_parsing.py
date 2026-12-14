import pytest
from langchain_core.messages import HumanMessage, AIMessage

from app.agent import agent_factory
from app.agent.memory import session_memory


def test_history_to_messages_converts_roles_correctly():
    history = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello there"},
    ]

    msgs = agent_factory._history_to_messages(history)

    assert len(msgs) == 2
    assert isinstance(msgs[0], HumanMessage)
    assert msgs[0].content == "hi"
    assert isinstance(msgs[1], AIMessage)
    assert msgs[1].content == "hello there"


def test_history_to_messages_empty_list_returns_empty():
    assert agent_factory._history_to_messages([]) == []


class _FakeAction:
    def __init__(self, tool):
        self.tool = tool


class _StubExecutor:
    def __init__(self, output, intermediate_steps):
        self._output = output
        self._steps = intermediate_steps

    def invoke(self, *args, **kwargs):
        return {"output": self._output, "intermediate_steps": self._steps}


@pytest.fixture(autouse=True)
def _clean_session():
    session_id = "test-session-parsing"
    session_memory.delete(session_id)
    yield session_id
    session_memory.delete(session_id)


def test_run_agent_turn_extracts_properties_from_search_listings_step(monkeypatch, _clean_session):
    session_id = _clean_session
    steps = [
        (_FakeAction("search_listings"), {"listings": [{"id": "p1", "title": "Home"}], "count": 1}),
    ]
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("here you go", steps))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "show me homes")

    assert result["properties"] == [{"id": "p1", "title": "Home"}]
    assert result["rental_listings"] == []


def test_run_agent_turn_extracts_rental_listings_and_builds_map_data(monkeypatch, _clean_session):
    session_id = _clean_session
    steps = [
        (
            _FakeAction("geocode_location"),
            {"lat": 17.4, "lon": 78.3, "display_name": "Kondapur"},
        ),
        (
            _FakeAction("search_rental_listings"),
            {"listings": [{"title": "Rental A", "price": 25000}], "count": 1},
        ),
    ]
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("found some", steps))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "rentals in kondapur")

    assert result["rental_listings"] == [{"title": "Rental A", "price": 25000}]
    assert result["map_data"]["center"] == {"lat": 17.4, "lon": 78.3, "label": "Kondapur"}
    assert result["map_data"]["rental_listings"] == [{"title": "Rental A", "price": 25000}]


def test_run_agent_turn_extracts_amenities_from_find_nearby_places_step(monkeypatch, _clean_session):
    session_id = _clean_session
    steps = [
        (_FakeAction("find_nearby_places"), {"places": [{"name": "Gym", "distance_m": 200}]}),
    ]
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("nearby stuff", steps))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "what's nearby")

    assert result["map_data"]["amenities"] == [{"name": "Gym", "distance_m": 200}]


def test_run_agent_turn_map_data_is_none_when_no_relevant_steps(monkeypatch, _clean_session):
    session_id = _clean_session
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("just chatting", []))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "hi")

    assert result["map_data"] is None


def test_run_agent_turn_records_conversation_history(monkeypatch, _clean_session):
    session_id = _clean_session
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("hello!", []))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    agent_factory.run_agent_turn(session_id, "hi")

    history = session_memory.get(session_id)["conversation_history"]
    assert history[-2] == {"role": "user", "content": "hi"}
    assert history[-1] == {"role": "assistant", "content": "hello!"}


def test_run_agent_turn_first_geocode_wins_for_map_center(monkeypatch, _clean_session):
    session_id = _clean_session
    steps = [
        (_FakeAction("geocode_location"), {"lat": 1.0, "lon": 1.0, "display_name": "First"}),
        (_FakeAction("geocode_location"), {"lat": 2.0, "lon": 2.0, "display_name": "Second"}),
    ]
    monkeypatch.setattr(agent_factory, "build_agent_executor", lambda sid: _StubExecutor("ok", steps))
    monkeypatch.setattr(agent_factory, "get_langfuse_handler", lambda sid: None)

    result = agent_factory.run_agent_turn(session_id, "where")

    assert result["map_data"]["center"]["label"] == "First"
