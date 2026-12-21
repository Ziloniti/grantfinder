"""Shared fixtures: every test gets its own temporary SQLite database file,
built by running the real Alembic migrations (not Base.metadata.create_all)."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import make_engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def alembic_config(database_url: str) -> Config:
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    return f"sqlite:///{(tmp_path / 'test.db').as_posix()}"


@pytest.fixture
def migrated_engine(database_url: str) -> Iterator[Engine]:
    command.upgrade(alembic_config(database_url), "head")
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(migrated_engine: Engine) -> Iterator[Session]:
    with sessionmaker(bind=migrated_engine, expire_on_commit=False)() as session:
        yield session


# Fixed reference date for deterministic demo data (the course defence date).
REF_DATE = date(2026, 12, 21)


@pytest.fixture
def seeded_session(db_session: Session) -> Session:
    from app.demo_data import seed_demo_data

    assert seed_demo_data(db_session, REF_DATE).seeded
    return db_session


@pytest.fixture
def make_client(database_url: str, migrated_engine: Engine):
    """Build a TestClient for an app bound to this test's database, with a fixed 'today'."""
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.deps import get_today
    from app.main import create_app

    clients = []

    def factory(seed: bool = True, **settings_overrides) -> TestClient:
        if seed:
            from app.demo_data import seed_demo_data

            with sessionmaker(bind=migrated_engine)() as session:
                seed_demo_data(session, REF_DATE)
        settings = Settings(environment="test", database_url=database_url, **settings_overrides)
        app = create_app(settings)
        app.dependency_overrides[get_today] = lambda: REF_DATE
        client = TestClient(app)
        client.__enter__()
        clients.append(client)
        return client

    yield factory
    for client in clients:
        client.__exit__(None, None, None)
        client.app.state.engine.dispose()
