"""Deployment helpers: start-up migration, backup, packaging hygiene."""

import sqlite3
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.database import make_engine
from app.models import Opportunity
from scripts.backup_db import main as backup_main
from scripts.start import migrate
from tests.conftest import PROJECT_ROOT


def test_start_migration_is_idempotent_and_keeps_data(tmp_path):
    url = f"sqlite:///{(tmp_path / 'live.db').as_posix()}"
    migrate(url)
    engine = make_engine(url)
    from app.demo_data import seed_demo_data
    from tests.conftest import REF_DATE

    with sessionmaker(bind=engine)() as s:
        seed_demo_data(s, REF_DATE)
    migrate(url)  # second start: nothing lost
    with sessionmaker(bind=engine)() as s:
        assert s.scalar(select(func.count()).select_from(Opportunity)) == 18
    engine.dispose()


def test_backup_creates_consistent_copy(seeded_session, database_url, tmp_path, capsys):
    out = tmp_path / "backup" / "copy.db"
    assert backup_main(["--database-url", database_url, "--output", str(out)]) == 0
    with sqlite3.connect(out) as conn:
        assert conn.execute("select count(*) from opportunities").fetchone()[0] == 18
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert "Backup written" in capsys.readouterr().out


def test_dockerignore_excludes_secrets_and_data():
    ignored = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8").split()
    for entry in (".env", "data", "*.db", ".git", "GrantFinder_Claude_Code_Master_Prompt.md"):
        assert entry in ignored


def test_compose_binds_loopback_and_uses_named_volume():
    compose = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert '"127.0.0.1:${GRANTFINDER_HOST_PORT:-8000}:8000"' in compose
    assert "grantfinder-data:/app/data" in compose
    assert "GRANTFINDER_ENVIRONMENT: production" in compose


def test_dockerfile_runs_as_non_root_with_healthcheck():
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "USER grantfinder" in dockerfile
    assert "HEALTHCHECK" in dockerfile and "/healthz" in dockerfile
    assert "FROM python:3.12-slim" in dockerfile


def test_stylesheet_link_is_relative():
    """Regression: an absolute url_for() link becomes http:// behind an HTTPS tunnel (mixed content)."""
    base = (PROJECT_ROOT / "app" / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'href="/static/css/app.css"' in base
    assert "url_for(" not in "".join(p.read_text(encoding="utf-8") for p in
                                     Path(PROJECT_ROOT / "app" / "templates").rglob("*.html"))
