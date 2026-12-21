"""Schema, migration and database-level integrity tests."""

from datetime import UTC, date, datetime

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, make_engine
from app.models import (
    ConsortiumRequirement,
    DeadlineType,
    FundingBasis,
    Opportunity,
    OpportunityStatus,
    Programme,
)
from tests.conftest import alembic_config

# ---------------------------------------------------------------- helpers


def make_programme(**overrides) -> Programme:
    values = dict(
        name="Test Programme",
        organisation="Test Agency",
        website_url="https://example.com/programme",
        description="Fictional programme for tests.",
    )
    values.update(overrides)
    return Programme(**values)


def make_opportunity(programme: Programme, **overrides) -> Opportunity:
    values = dict(
        programme=programme,
        title="Test call",
        source_url="https://example.com/call",
        deadline=date(2027, 2, 15),
        deadline_type=DeadlineType.FIXED,
    )
    values.update(overrides)
    return Opportunity(**values)


VALID_RAW_ROW = {
    "title": "Raw call",
    "description": "",
    "source_url": "https://example.com/raw",
    "deadline": None,
    "deadline_type": "unknown",
    "funding_max_eur": None,
    "funding_basis": "unknown",
    "funding_rate_pct": None,
    "trl_min": None,
    "trl_max": None,
    "consortium_requirement": "unknown",
    "status": "discovered",
    "relevance_score": None,
}


def insert_raw_opportunity(session: Session, programme_id: int, **overrides) -> None:
    """Bypass the ORM to prove the *database* enforces the rule."""
    row = {**VALID_RAW_ROW, **overrides, "programme_id": programme_id}
    columns = ", ".join(row) + ", created_at, updated_at"
    params = ", ".join(f":{c}" for c in row) + ", CURRENT_TIMESTAMP, CURRENT_TIMESTAMP"
    session.execute(text(f"INSERT INTO opportunities ({columns}) VALUES ({params})"), row)
    session.flush()


@pytest.fixture
def programme(db_session: Session) -> Programme:
    p = make_programme()
    db_session.add(p)
    db_session.commit()
    return p


# ---------------------------------------------------------------- migrations


def test_migration_creates_tables_and_indexes(migrated_engine):
    inspector = inspect(migrated_engine)
    assert {"programmes", "opportunities", "alembic_version"} <= set(inspector.get_table_names())

    indexed = {tuple(ix["column_names"]) for ix in inspector.get_indexes("opportunities")}
    assert {("programme_id",), ("status",), ("deadline",), ("relevance_score",)} <= indexed

    (fk,) = inspector.get_foreign_keys("opportunities")
    assert fk["referred_table"] == "programmes"
    assert fk["constrained_columns"] == ["programme_id"]
    assert fk["options"].get("ondelete") == "RESTRICT"


def test_migrations_match_orm_models(migrated_engine):
    """Guards against model changes without a matching migration."""
    with migrated_engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == []


def test_downgrade_and_upgrade_round_trip(database_url, migrated_engine):
    cfg = alembic_config(database_url)
    command.downgrade(cfg, "base")
    assert "opportunities" not in inspect(migrated_engine).get_table_names()
    command.upgrade(cfg, "head")
    assert "opportunities" in inspect(migrated_engine).get_table_names()


# ---------------------------------------------------------------- foreign keys


def test_foreign_keys_enabled_on_every_connection(migrated_engine):
    for _ in range(2):
        with migrated_engine.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_invalid_programme_reference_rejected(db_session):
    with pytest.raises(IntegrityError):
        insert_raw_opportunity(db_session, programme_id=9999)


def test_programme_with_opportunities_cannot_be_deleted(db_session, programme):
    db_session.add(make_opportunity(programme))
    db_session.commit()

    db_session.delete(programme)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    assert db_session.scalar(select(Opportunity).where(Opportunity.programme_id == programme.id))


# ---------------------------------------------------------------- CHECK constraints


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"title": "   "}, id="blank-title"),
        pytest.param({"funding_max_eur": -1}, id="negative-funding"),
        pytest.param({"funding_rate_pct": 101}, id="rate-over-100"),
        pytest.param({"funding_rate_pct": -5}, id="rate-negative"),
        pytest.param({"relevance_score": 0}, id="score-below-1"),
        pytest.param({"relevance_score": 11}, id="score-above-10"),
        pytest.param({"trl_min": 0}, id="trl-min-below-1"),
        pytest.param({"trl_max": 10}, id="trl-max-above-9"),
        pytest.param({"trl_min": 7, "trl_max": 4}, id="trl-min-greater-than-max"),
        pytest.param({"deadline_type": "fixed", "deadline": None}, id="fixed-without-date"),
        pytest.param({"deadline_type": "rolling", "deadline": "2027-01-01"}, id="rolling-with-date"),
        pytest.param({"status": "won"}, id="unknown-status"),
        pytest.param({"funding_basis": "total"}, id="unknown-funding-basis"),
    ],
)
def test_database_rejects_invalid_values(db_session, programme, overrides):
    with pytest.raises(IntegrityError):
        insert_raw_opportunity(db_session, programme.id, **overrides)
    db_session.rollback()
    assert db_session.scalar(select(Opportunity)) is None


def test_blank_programme_name_rejected(db_session):
    db_session.add(make_programme(name="  "))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_duplicate_programme_name_rejected(db_session, programme):
    db_session.add(make_programme())
    with pytest.raises(IntegrityError):
        db_session.commit()


# ---------------------------------------------------------------- valid data


def test_valid_opportunity_round_trip(db_session, programme):
    opp = make_opportunity(
        programme,
        funding_max_eur=250_000,
        funding_basis=FundingBasis.PER_APPLICANT,
        funding_rate_pct=70,
        trl_min=5,
        trl_max=7,
        consortium_requirement=ConsortiumRequirement.SOLO_ALLOWED,
        status=OpportunityStatus.EVALUATING,
        relevance_score=8,
    )
    db_session.add(opp)
    db_session.commit()
    db_session.expire_all()

    loaded = db_session.get(Opportunity, opp.id)
    assert loaded.programme.name == "Test Programme"
    assert loaded.deadline == date(2027, 2, 15)
    assert loaded.status is OpportunityStatus.EVALUATING
    assert programme.opportunities == [loaded]
    # Enum values are stored as readable lowercase strings.
    raw = db_session.execute(text("SELECT status, funding_basis FROM opportunities")).one()
    assert tuple(raw) == ("evaluating", "per_applicant")


def test_unknown_values_default_to_null_or_unknown(db_session, programme):
    opp = Opportunity(
        programme=programme, title="Sparse call", source_url="https://example.com/sparse"
    )
    db_session.add(opp)
    db_session.commit()

    assert opp.deadline is None and opp.deadline_type is DeadlineType.UNKNOWN
    assert opp.funding_max_eur is None and opp.funding_basis is FundingBasis.UNKNOWN
    assert opp.trl_min is None and opp.trl_max is None
    assert opp.consortium_requirement is ConsortiumRequirement.UNKNOWN
    assert opp.status is OpportunityStatus.DISCOVERED
    assert opp.relevance_score is None


def test_timestamps_are_utc_and_updated_on_change(db_session, programme):
    opp = make_opportunity(programme)
    db_session.add(opp)
    db_session.commit()
    db_session.expire_all()

    created = opp.created_at
    assert created.tzinfo is UTC
    assert abs((datetime.now(UTC) - created).total_seconds()) < 60
    first_updated = opp.updated_at

    opp.next_action = "Read the call text"
    db_session.commit()
    db_session.expire_all()
    assert opp.created_at == created
    assert opp.updated_at > first_updated


def test_data_persists_after_engine_restart(database_url, migrated_engine):
    with sessionmaker(bind=migrated_engine)() as session:
        p = make_programme()
        session.add(make_opportunity(p, title="Persistent call"))
        session.commit()
    migrated_engine.dispose()

    fresh_engine = make_engine(database_url)
    try:
        with sessionmaker(bind=fresh_engine)() as session:
            titles = session.scalars(select(Opportunity.title)).all()
        assert titles == ["Persistent call"]
    finally:
        fresh_engine.dispose()
