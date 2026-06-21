import os

os.environ["AUTH_REQUIRED"] = "false"

from starlette.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "version" in body


def test_root_ok():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"]


def test_company_requires_valid_ticker():
    # Nonsense ticker should 404 (resolves no market data), not crash.
    r = client.get("/companies/__nope__zzz")
    assert r.status_code in (404, 502)
