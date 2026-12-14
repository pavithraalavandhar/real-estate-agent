def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_root_returns_message(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Real Estate Assistant API" in resp.json()["message"]
