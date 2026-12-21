"""Administrator login, authorization on every write route, CSRF, throttling and config safety."""

import re
import secrets

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.auth import hash_password, safe_next
from app.config import ConfigurationError, Settings
from app.main import create_app
from app.models import Opportunity, Programme

PASSWORD = secrets.token_urlsafe(24)  # random per test run; no fixed credential in the repository
PASSWORD_HASH = hash_password(PASSWORD)
SECRET = secrets.token_urlsafe(48)


@pytest.fixture
def client(make_client):
    return make_client(admin_password_hash=PASSWORD_HASH, session_secret=SECRET)


def csrf_from(html: str) -> str:
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def login(client, password=PASSWORD, username="admin"):
    token = csrf_from(client.get("/login").text)
    return client.post("/login", data={"username": username, "password": password, "csrf_token": token,
                                       "next": "/"}, follow_redirects=False)


def count(engine, model) -> int:
    with sessionmaker(bind=engine)() as s:
        return s.scalar(select(func.count()).select_from(model))


def first_opportunity(engine) -> Opportunity:
    with sessionmaker(bind=engine, expire_on_commit=False)() as s:
        return s.scalars(select(Opportunity).order_by(Opportunity.id)).first()


def opportunity_form(client, opp_id=None, **overrides) -> dict:
    """Take the real edit/new form, read its CSRF token and fill valid values."""
    url = f"/opportunities/{opp_id}/edit" if opp_id else "/opportunities/new"
    html = client.get(url).text
    data = {
        "csrf_token": csrf_from(html), "programme_id": "1", "title": "Created in test",
        "description": "", "source_url": "https://example.com/test", "deadline_type": "fixed",
        "deadline": "2027-02-01", "funding_max_eur": "50000", "funding_basis": "per_applicant",
        "funding_rate_pct": "50", "trl_min": "4", "trl_max": "6", "consortium_requirement": "solo_allowed",
        "status": "discovered", "relevance_score": "5", "next_action": "", "last_verified_at": "",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------- anonymous access


def test_anonymous_can_read_but_sees_no_edit_controls(client):
    assert client.get("/opportunities").status_code == 200
    html = client.get("/opportunities/1").text
    assert "/opportunities/1/edit" not in html
    assert "Add opportunity" not in client.get("/opportunities").text
    assert "Admin sign in" in html


@pytest.mark.parametrize("path", ["/opportunities/new", "/opportunities/1/edit", "/programmes/new",
                                  "/programmes/1/edit"])
def test_anonymous_form_pages_redirect_to_login(client, path):
    r = client.get(path, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/login?next=")


def test_anonymous_create_rejected_and_nothing_saved(client, migrated_engine):
    before = count(migrated_engine, Opportunity)
    r = client.post("/opportunities/new", data={"title": "Hack", "programme_id": "1",
                                                "source_url": "https://example.com"})
    assert r.status_code == 403
    assert count(migrated_engine, Opportunity) == before


def test_anonymous_edit_rejected_and_record_unchanged(client, migrated_engine):
    opp = first_opportunity(migrated_engine)
    r = client.post(f"/opportunities/{opp.id}/edit", data={"title": "Hacked"})
    assert r.status_code == 403
    assert first_opportunity(migrated_engine).title == opp.title


def test_anonymous_programme_create_rejected(client, migrated_engine):
    before = count(migrated_engine, Programme)
    assert client.post("/programmes/new", data={"name": "X", "organisation": "Y"}).status_code == 403
    assert count(migrated_engine, Programme) == before


# ---------------------------------------------------------------- login


def test_wrong_password_rejected(client):
    r = login(client, password="wrong")
    assert r.status_code == 400
    assert "Incorrect username or password." in r.text
    assert client.get("/opportunities/new", follow_redirects=False).status_code == 303


def test_wrong_username_rejected(client):
    assert login(client, username="root").status_code == 400


def test_login_success_sets_secure_session(client):
    r = login(client)
    assert r.status_code == 303 and r.headers["location"] == "/"
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.get("/opportunities/new").status_code == 200
    assert "Signed in as" in client.get("/").text


def test_login_without_csrf_rejected(client):
    r = client.post("/login", data={"username": "admin", "password": PASSWORD})
    assert r.status_code == 403


def test_login_lockout_after_repeated_failures(client):
    for _ in range(5):
        assert login(client, password="wrong").status_code == 400
    r = login(client)  # even the correct password is refused while locked
    assert r.status_code == 429
    assert "Too many failed attempts" in r.text


def test_login_disabled_without_configured_hash(make_client):
    c = make_client(session_secret=SECRET)  # no admin_password_hash
    r = login(c)
    assert r.status_code == 503
    assert "not configured" in r.text


@pytest.mark.parametrize("target,expected", [
    ("/opportunities", "/opportunities"), ("//evil.example", "/"), ("https://evil.example", "/"),
    ("/\\evil.example", "/"), ("", "/"), (None, "/"),
])
def test_safe_next_prevents_open_redirect(target, expected):
    assert safe_next(target) == expected


def test_logout_requires_csrf_and_ends_session(client):
    login(client)
    assert client.post("/logout", data={}).status_code == 403
    token = csrf_from(client.get("/").text)
    r = client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert r.status_code == 303
    assert client.get("/opportunities/new", follow_redirects=False).status_code == 303


# ---------------------------------------------------------------- authenticated writes


def test_create_opportunity_via_form(client, migrated_engine):
    login(client)
    before = count(migrated_engine, Opportunity)
    r = client.post("/opportunities/new", data=opportunity_form(client), follow_redirects=False)
    assert r.status_code == 303
    detail = client.get(r.headers["location"])
    assert "Created in test" in detail.text and "Opportunity created." in detail.text
    assert count(migrated_engine, Opportunity) == before + 1


def test_csrf_failure_on_create_saves_nothing(client, migrated_engine):
    login(client)
    before = count(migrated_engine, Opportunity)
    data = opportunity_form(client, csrf_token="forged")
    r = client.post("/opportunities/new", data=data)
    assert r.status_code == 403
    assert count(migrated_engine, Opportunity) == before


def test_invalid_form_shows_field_errors_and_keeps_values(client, migrated_engine):
    login(client)
    before = count(migrated_engine, Opportunity)
    data = opportunity_form(client, title="Keep me", relevance_score="15", trl_min="8", trl_max="3",
                            source_url="not-a-url")
    r = client.post("/opportunities/new", data=data)
    assert r.status_code == 400
    assert "Nothing was saved" in r.text
    assert "Relevance score must be between 1 and 10." in r.text
    assert "Maximum TRL must be greater than or equal to minimum TRL." in r.text
    assert "starting with http:// or https://" in r.text
    assert 'value="Keep me"' in r.text  # entered values preserved
    assert 'aria-invalid="true"' in r.text
    assert count(migrated_engine, Opportunity) == before


def test_edit_opportunity_changes_deadline(client, migrated_engine):
    login(client)
    opp = first_opportunity(migrated_engine)
    data = opportunity_form(client, opp.id, title=opp.title, deadline="2027-01-02",
                            programme_id=str(opp.programme_id))
    r = client.post(f"/opportunities/{opp.id}/edit", data=data, follow_redirects=False)
    assert r.status_code == 303
    assert first_opportunity(migrated_engine).deadline.isoformat() == "2027-01-02"
    assert "Changes saved." in client.get(r.headers["location"]).text


def test_edit_form_prefills_current_values(client, migrated_engine):
    login(client)
    opp = first_opportunity(migrated_engine)
    html = client.get(f"/opportunities/{opp.id}/edit").text
    assert f'value="{opp.title}"' in html
    assert f'value="{opp.deadline.isoformat()}"' in html


def test_edit_missing_opportunity_404(client):
    login(client)
    assert client.get("/opportunities/99999/edit").status_code == 404


def test_programme_create_and_duplicate_name(client, migrated_engine):
    login(client)
    token = csrf_from(client.get("/programmes/new").text)
    r = client.post("/programmes/new", data={"csrf_token": token, "name": "Test Programme X",
                                             "organisation": "Org", "website_url": "", "description": ""},
                    follow_redirects=False)
    assert r.status_code == 303
    r = client.post("/programmes/new", data={"csrf_token": token, "name": "test programme x",
                                             "organisation": "Org", "website_url": "", "description": ""})
    assert r.status_code == 400 and "already exists" in r.text


# ---------------------------------------------------------------- headers and production config


def test_security_headers(client):
    r = client.get("/")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "script-src 'none'" in r.headers["content-security-policy"]


def test_oversized_request_rejected(client):
    r = client.post("/login", content=b"x" * 1_100_000,
                    headers={"content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 413


@pytest.mark.parametrize("overrides", [
    {},
    {"session_secret": SECRET},
    {"admin_password_hash": PASSWORD_HASH},
    {"session_secret": "change-me-change-me-change-me-change-me", "admin_password_hash": PASSWORD_HASH},
    {"session_secret": "short", "admin_password_hash": PASSWORD_HASH},
    {"session_secret": SECRET, "admin_password_hash": "plaintext-password"},
])
def test_production_refuses_missing_or_placeholder_secrets(database_url, overrides):
    with pytest.raises(ConfigurationError):
        create_app(Settings(environment="production", database_url=database_url, **overrides))


def test_production_cookie_is_secure(database_url, migrated_engine):
    from fastapi.testclient import TestClient

    app = create_app(Settings(environment="production", database_url=database_url,
                              session_secret=SECRET, admin_password_hash=PASSWORD_HASH))
    with TestClient(app, base_url="https://testserver") as c:
        assert c.get("/docs").status_code == 404
        r = login(c)
        assert r.status_code == 303
        assert "secure" in r.headers["set-cookie"].lower()
        assert "strict-transport-security" in c.get("/").headers
    app.state.engine.dispose()


def test_hash_password_script(monkeypatch, capsys):
    from argon2 import PasswordHasher

    from scripts import hash_password as script

    monkeypatch.setattr(script.getpass, "getpass", lambda prompt="": "a long enough password")
    assert script.main() == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith("GRANTFINDER_ADMIN_PASSWORD_HASH='$argon2id$") and line.endswith("'")
    assert PasswordHasher().verify(line.split("'")[1], "a long enough password")

    monkeypatch.setattr(script.getpass, "getpass", lambda prompt="": "short")
    assert script.main() == 1
