import secrets

from fastapi.testclient import TestClient

from app.auth import hash_password
from app.config import Settings
from app.main import create_app


def test_healthz_returns_ok(tmp_path):
    settings = Settings(environment="test", database_url=f"sqlite:///{(tmp_path / 'h.db').as_posix()}")
    client = TestClient(create_app(settings))
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_docs_disabled_in_production(tmp_path):
    # Production requires real secrets (see test_auth); test-only values are used here.
    settings = Settings(environment="production", database_url=f"sqlite:///{(tmp_path / 'h.db').as_posix()}",
                        session_secret=secrets.token_urlsafe(48),
                        admin_password_hash=hash_password(secrets.token_urlsafe(24)))
    client = TestClient(create_app(settings))
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/healthz").status_code == 200
