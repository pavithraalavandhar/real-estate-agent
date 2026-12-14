import pytest

from app.agent.memory import SessionMemory


@pytest.fixture
def mem():
    return SessionMemory()


def test_get_creates_default_state_for_new_session(mem):
    state = mem.get("s1")
    assert state["session_id"] == "s1"
    assert state["budget"] is None
    assert state["preferred_localities"] == []
    assert state["conversation_history"] == []


def test_get_returns_a_copy_not_the_live_dict(mem):
    state = mem.get("s1")
    state["budget"] = 999999
    fresh = mem.get("s1")
    assert fresh["budget"] is None  # mutation of the returned copy must not leak back


def test_update_sets_scalar_fields(mem):
    state = mem.update("s1", budget=25000, family_size=4)
    assert state["budget"] == 25000
    assert state["family_size"] == 4


def test_update_ignores_none_values(mem):
    mem.update("s1", budget=25000)
    state = mem.update("s1", budget=None)
    assert state["budget"] == 25000  # not overwritten by None


def test_update_merges_list_fields_as_a_union(mem):
    mem.update("s1", preferred_localities=["Kondapur"])
    state = mem.update("s1", preferred_localities=["Gachibowli"])
    assert set(state["preferred_localities"]) == {"Kondapur", "Gachibowli"}


def test_update_list_field_accepts_a_single_scalar_too(mem):
    state = mem.update("s1", must_have_amenities="gym")
    assert state["must_have_amenities"] == ["gym"]


def test_update_list_field_dedupes(mem):
    mem.update("s1", liked_homes=["listing_1"])
    state = mem.update("s1", liked_homes=["listing_1", "listing_2"])
    assert set(state["liked_homes"]) == {"listing_1", "listing_2"}


def test_append_history_appends_in_order(mem):
    mem.append_history("s1", "user", "hi")
    mem.append_history("s1", "assistant", "hello")
    history = mem.get("s1")["conversation_history"]
    assert history == [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]


def test_append_history_trims_to_max_turns(mem):
    for i in range(20):
        mem.append_history("s1", "user", f"msg {i}", max_turns=5)
    history = mem.get("s1")["conversation_history"]
    assert len(history) == 5
    assert history[-1]["content"] == "msg 19"


def test_reset_clears_state_back_to_default(mem):
    mem.update("s1", budget=1000)
    mem.append_history("s1", "user", "hi")
    mem.reset("s1")
    state = mem.get("s1")
    assert state["budget"] is None
    assert state["conversation_history"] == []


def test_delete_removes_session_entirely(mem):
    mem.update("s1", budget=1000)
    mem.delete("s1")
    # get() recreates a fresh default state since the session no longer exists
    state = mem.get("s1")
    assert state["budget"] is None


def test_sessions_are_isolated_from_each_other(mem):
    mem.update("s1", budget=1000)
    mem.update("s2", budget=2000)
    assert mem.get("s1")["budget"] == 1000
    assert mem.get("s2")["budget"] == 2000
