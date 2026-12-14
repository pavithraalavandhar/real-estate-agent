import os

import pytest

# Make sure tests never accidentally hit real external services even if a
# developer's shell has real keys exported.
os.environ.setdefault("AUTH_ENABLED", "false")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("TAVILY_API_KEY", "")
os.environ.setdefault("OPENTRIPMAP_API_KEY", "")
os.environ.setdefault("LANGFUSE_SECRET_KEY", "")
os.environ.setdefault("LANGFUSE_PUBLIC_KEY", "")


@pytest.fixture
def app():
    from app.main import app as fastapi_app

    return fastapi_app


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    return TestClient(app)


@pytest.fixture
def no_auth(monkeypatch):
    """Force auth_enabled off for the duration of a test regardless of env."""
    from app.config import settings

    monkeypatch.setattr(settings, "auth_enabled", False)
    return settings
