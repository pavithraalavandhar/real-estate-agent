import pytest
from fastapi import HTTPException
from jose.exceptions import ExpiredSignatureError, JWTClaimsError, JWTError

from app.auth import jwt_validator


@pytest.fixture(autouse=True)
def _reset_jwks_cache():
    jwt_validator._jwks_cache = None
    yield
    jwt_validator._jwks_cache = None


def test_get_current_user_returns_anonymous_when_auth_disabled(monkeypatch):
    monkeypatch.setattr(jwt_validator.settings, "auth_enabled", False)

    user = jwt_validator.get_current_user(credentials=None)

    assert user == {"sub": "anonymous", "auth_disabled": True}


def test_get_current_user_raises_401_when_no_credentials_and_auth_enabled(monkeypatch):
    monkeypatch.setattr(jwt_validator.settings, "auth_enabled", True)

    with pytest.raises(HTTPException) as exc_info:
        jwt_validator.get_current_user(credentials=None)

    assert exc_info.value.status_code == 401


def test_get_current_user_delegates_to_verify_token_when_credentials_present(monkeypatch):
    monkeypatch.setattr(jwt_validator.settings, "auth_enabled", True)
    monkeypatch.setattr(jwt_validator, "verify_token", lambda token: {"sub": "user123"})

    class _Creds:
        credentials = "some.jwt.token"

    user = jwt_validator.get_current_user(credentials=_Creds())

    assert user == {"sub": "user123"}


def test_get_jwks_fetches_and_caches(monkeypatch):
    monkeypatch.setattr(jwt_validator.settings, "auth0_domain", "example.auth0.com")
    calls = []

    class _FakeResp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"keys": [{"kid": "abc"}]}

    def _fake_get(url, timeout=None):
        calls.append(url)
        return _FakeResp()

    monkeypatch.setattr(jwt_validator.requests, "get", _fake_get)

    first = jwt_validator._get_jwks()
    second = jwt_validator._get_jwks()

    assert first == {"keys": [{"kid": "abc"}]}
    assert second == first
    assert len(calls) == 1  # cached on the second call
    assert calls[0] == "https://example.auth0.com/.well-known/jwks.json"


def test_get_rsa_key_returns_matching_key(monkeypatch):
    monkeypatch.setattr(
        jwt_validator, "_get_jwks", lambda: {"keys": [{"kty": "RSA", "kid": "kid1", "use": "sig", "n": "n1", "e": "e1"}]}
    )
    monkeypatch.setattr(jwt_validator.jwt, "get_unverified_header", lambda token: {"kid": "kid1"})

    key = jwt_validator._get_rsa_key("fake.token.here")

    assert key == {"kty": "RSA", "kid": "kid1", "use": "sig", "n": "n1", "e": "e1"}


def test_get_rsa_key_raises_401_when_no_matching_kid(monkeypatch):
    monkeypatch.setattr(jwt_validator, "_get_jwks", lambda: {"keys": [{"kid": "other"}]})
    monkeypatch.setattr(jwt_validator.jwt, "get_unverified_header", lambda token: {"kid": "kid1"})

    with pytest.raises(HTTPException) as exc_info:
        jwt_validator._get_rsa_key("fake.token.here")

    assert exc_info.value.status_code == 401


def test_verify_token_success(monkeypatch):
    monkeypatch.setattr(jwt_validator, "_get_rsa_key", lambda token: {"kid": "kid1"})
    monkeypatch.setattr(jwt_validator.jwt, "decode", lambda *a, **k: {"sub": "user123"})

    payload = jwt_validator.verify_token("fake.token.here")

    assert payload == {"sub": "user123"}


def test_verify_token_expired_raises_401(monkeypatch):
    monkeypatch.setattr(jwt_validator, "_get_rsa_key", lambda token: {"kid": "kid1"})

    def _raise(*a, **k):
        raise ExpiredSignatureError("expired")

    monkeypatch.setattr(jwt_validator.jwt, "decode", _raise)

    with pytest.raises(HTTPException) as exc_info:
        jwt_validator.verify_token("fake.token.here")

    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_verify_token_bad_claims_raises_401(monkeypatch):
    monkeypatch.setattr(jwt_validator, "_get_rsa_key", lambda token: {"kid": "kid1"})

    def _raise(*a, **k):
        raise JWTClaimsError("bad claims")

    monkeypatch.setattr(jwt_validator.jwt, "decode", _raise)

    with pytest.raises(HTTPException) as exc_info:
        jwt_validator.verify_token("fake.token.here")

    assert exc_info.value.status_code == 401


def test_verify_token_invalid_token_raises_401(monkeypatch):
    monkeypatch.setattr(jwt_validator, "_get_rsa_key", lambda token: {"kid": "kid1"})

    def _raise(*a, **k):
        raise JWTError("malformed")

    monkeypatch.setattr(jwt_validator.jwt, "decode", _raise)

    with pytest.raises(HTTPException) as exc_info:
        jwt_validator.verify_token("fake.token.here")

    assert exc_info.value.status_code == 401
    assert "Invalid token" in exc_info.value.detail
