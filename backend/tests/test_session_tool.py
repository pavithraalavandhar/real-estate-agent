import pytest

from app.agent.memory import session_memory
from app.tools.session_tool import make_update_preferences_tool


@pytest.fixture(autouse=True)
def _clean_session():
    session_id = "test-session-prefs"
    session_memory.delete(session_id)
    yield session_id
    session_memory.delete(session_id)


def test_tool_name_and_updates_budget(_clean_session):
    session_id = _clean_session
    update_tool = make_update_preferences_tool(session_id)
    assert update_tool.name == "update_session_preferences"

    result = update_tool.invoke({"budget": 30000})

    assert result["status"] == "updated"
    assert result["session_state"]["budget"] == 30000
    assert session_memory.get(session_id)["budget"] == 30000


def test_tool_is_scoped_to_its_own_session(_clean_session):
    other_session = "other-session"
    session_memory.delete(other_session)
    try:
        tool_a = make_update_preferences_tool(_clean_session)
        tool_a.invoke({"budget": 10000})

        assert session_memory.get(_clean_session)["budget"] == 10000
        assert session_memory.get(other_session)["budget"] is None
    finally:
        session_memory.delete(other_session)


def test_commute_fields_are_combined_into_one_dict(_clean_session):
    update_tool = make_update_preferences_tool(_clean_session)

    result = update_tool.invoke(
        {"commute_mode": "drive", "commute_max_minutes": 30, "commute_destination": "Gachibowli office"}
    )

    assert result["session_state"]["commute"] == {
        "mode": "drive",
        "max_minutes": 30,
        "destination": "Gachibowli office",
    }


def test_commute_is_none_when_no_commute_fields_given(_clean_session):
    update_tool = make_update_preferences_tool(_clean_session)

    result = update_tool.invoke({"budget": 5000})

    assert result["session_state"]["commute"] is None


def test_liked_and_rejected_homes_are_tracked_separately(_clean_session):
    update_tool = make_update_preferences_tool(_clean_session)

    update_tool.invoke({"liked_home_ids": ["listing_1"]})
    result = update_tool.invoke({"rejected_home_ids": ["listing_2"]})

    assert result["session_state"]["liked_homes"] == ["listing_1"]
    assert result["session_state"]["rejected_homes"] == ["listing_2"]


def test_preferred_localities_accumulate_across_calls(_clean_session):
    update_tool = make_update_preferences_tool(_clean_session)

    update_tool.invoke({"preferred_localities": ["Kondapur"]})
    result = update_tool.invoke({"preferred_localities": ["Gachibowli"]})

    assert set(result["session_state"]["preferred_localities"]) == {"Kondapur", "Gachibowli"}
