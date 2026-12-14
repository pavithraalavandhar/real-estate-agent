from app.config import Settings


def test_settings_reads_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL_NAME", "gemini-custom")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://example.com,https://other.com")

    settings = Settings()

    assert settings.gemini_model_name == "gemini-custom"
    assert settings.auth_enabled is False
    assert settings.cors_origins == "https://example.com,https://other.com"


def test_settings_auth_enabled_defaults_true_when_unset(monkeypatch):
    monkeypatch.delenv("AUTH_ENABLED", raising=False)

    settings = Settings()

    assert settings.auth_enabled is True


def test_settings_auth_enabled_is_case_insensitive(monkeypatch):
    monkeypatch.setenv("AUTH_ENABLED", "FALSE")

    settings = Settings()

    assert settings.auth_enabled is False


def test_settings_tavily_api_key_defaults_empty_when_unset(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    settings = Settings()

    assert settings.tavily_api_key == ""
