from app.observability import langfuse_client


def test_get_langfuse_client_returns_none_when_not_configured(monkeypatch):
    monkeypatch.setattr(langfuse_client.settings, "langfuse_secret_key", "")
    monkeypatch.setattr(langfuse_client.settings, "langfuse_public_key", "")
    langfuse_client._langfuse_client = None

    assert langfuse_client.get_langfuse_client() is None


def test_get_langfuse_handler_returns_none_when_not_configured(monkeypatch):
    monkeypatch.setattr(langfuse_client.settings, "langfuse_secret_key", "")
    monkeypatch.setattr(langfuse_client.settings, "langfuse_public_key", "")

    assert langfuse_client.get_langfuse_handler("session-1") is None


def test_get_langfuse_handler_never_raises_even_if_construction_fails(monkeypatch):
    # Configured, but constructing the real handler may blow up (e.g. bad host,
    # package not installed, network unreachable) -- must degrade to None,
    # never raise, since callers treat this as a best-effort observability hook.
    monkeypatch.setattr(langfuse_client.settings, "langfuse_secret_key", "sk-fake")
    monkeypatch.setattr(langfuse_client.settings, "langfuse_public_key", "pk-fake")
    monkeypatch.setattr(langfuse_client.settings, "langfuse_host", "https://also-fake.example")

    try:
        langfuse_client.get_langfuse_handler("session-1")
    except Exception as e:  # pragma: no cover
        assert False, f"get_langfuse_handler must never raise, got: {e!r}"
