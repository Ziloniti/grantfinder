"""Tests for the fictional demo dataset and the safe seeding rules."""

from datetime import date, timedelta
from urllib.parse import urlparse

import pytest
from sqlalchemy import func, select

from app.demo_data import FICTIONAL_NOTE, OPPORTUNITIES, seed_demo_data
from app.models import (
    ConsortiumRequirement,
    DeadlineType,
    Opportunity,
    OpportunityStatus,
    Programme,
)
from scripts.seed_demo_data import main as seed_cli

REF = date(2026, 12, 21)


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


@pytest.fixture
def seeded(db_session):
    result = seed_demo_data(db_session, REF)
    assert result.seeded
    return db_session


def test_seed_creates_required_volume(seeded):
    assert count(seeded, Programme) == 5
    assert count(seeded, Opportunity) >= 15
    # Every programme is actually related to at least one opportunity.
    for programme in seeded.scalars(select(Programme)):
        assert programme.opportunities, programme.name


def test_seed_is_idempotent(seeded):
    before = (count(seeded, Programme), count(seeded, Opportunity))
    second = seed_demo_data(seeded, REF)
    assert not second.seeded
    assert (second.programmes_created, second.opportunities_created) == (0, 0)
    assert (count(seeded, Programme), count(seeded, Opportunity)) == before


def test_seed_never_touches_existing_data(db_session):
    own = Programme(name="My real programme", organisation="Someone", description="")
    db_session.add(own)
    db_session.commit()

    result = seed_demo_data(db_session, REF)

    assert not result.seeded
    assert "Nothing was changed" in result.message
    assert db_session.scalars(select(Programme.name)).all() == ["My real programme"]
    assert count(db_session, Opportunity) == 0


def test_human_edits_survive_reseeding(seeded):
    opp = seeded.scalars(select(Opportunity).order_by(Opportunity.id)).first()
    opp.deadline = date(2027, 6, 30)
    opp.next_action = "Edited by a human"
    seeded.commit()

    seed_demo_data(seeded, REF)
    seeded.expire_all()

    assert opp.deadline == date(2027, 6, 30)
    assert opp.next_action == "Edited by a human"


def test_demo_data_is_clearly_fictional(seeded):
    for p in seeded.scalars(select(Programme)):
        assert FICTIONAL_NOTE in p.description
        assert urlparse(p.website_url).hostname == "example.com"
    for o in seeded.scalars(select(Opportunity)):
        assert FICTIONAL_NOTE in o.description
        url = urlparse(o.source_url)
        assert url.scheme == "https" and url.hostname == "example.com"


def test_deadlines_cover_demo_scenarios(seeded):
    opps = seeded.scalars(select(Opportunity)).all()
    fixed = [o for o in opps if o.deadline_type is DeadlineType.FIXED]

    assert all(o.deadline is not None for o in fixed)
    assert all(o.deadline is None for o in opps if o.deadline_type is not DeadlineType.FIXED)

    upcoming_30 = [o for o in fixed if REF <= o.deadline <= REF + timedelta(days=30)]
    assert len(upcoming_30) >= 3
    assert any(o.deadline == REF for o in fixed), "deadline today"
    assert any(o.deadline == REF + timedelta(days=30) for o in fixed), "deadline on limit day"
    assert any(o.deadline == REF + timedelta(days=31) for o in fixed), "just outside limit"
    assert any(o.deadline < REF for o in fixed), "expired / historical"
    assert any(o.deadline_type is DeadlineType.ROLLING for o in opps)
    assert any(o.deadline_type is DeadlineType.UNKNOWN for o in opps)


def test_dataset_has_varied_attributes_for_filters(seeded):
    opps = seeded.scalars(select(Opportunity)).all()

    assert len({o.status for o in opps}) >= 6
    assert {OpportunityStatus.SUBMITTED, OpportunityStatus.ACCEPTED} <= {o.status for o in opps}
    assert len({o.consortium_requirement for o in opps}) == len(ConsortiumRequirement)

    # Unknowns are stored as NULL, never as fake zeros.
    assert any(o.funding_max_eur is None for o in opps)
    assert any(o.trl_min is None and o.trl_max is None for o in opps)
    assert any(o.relevance_score is None for o in opps)
    assert all(o.funding_max_eur is None or o.funding_max_eur > 0 for o in opps)

    # Demo question 2: TRL 6 with solo applications allowed has real matches.
    trl6_solo = [
        o for o in opps
        if o.consortium_requirement is ConsortiumRequirement.SOLO_ALLOWED
        and o.trl_min is not None and o.trl_max is not None
        and o.trl_min <= 6 <= o.trl_max
    ]
    assert len(trl6_solo) >= 3


def test_deterministic_for_same_reference_date(seeded):
    """Deadlines are offsets from the reference date, never from the wall clock."""
    stored = seeded.execute(
        select(Opportunity.title, Opportunity.deadline).order_by(Opportunity.title)
    ).all()
    expected = sorted(
        (o.title, REF + timedelta(days=o.deadline_offset) if o.deadline_offset is not None else None)
        for o in OPPORTUNITIES
    )
    assert [tuple(r) for r in stored] == expected


# ---------------------------------------------------------------- CLI


def test_cli_seeds_then_skips(database_url, migrated_engine, capsys):
    assert seed_cli(["--database-url", database_url, "--reference-date", "2026-12-21"]) == 0
    assert "Seeded 5 fictional programmes" in capsys.readouterr().out

    assert seed_cli(["--database-url", database_url]) == 0
    assert "Nothing was changed" in capsys.readouterr().out


def test_cli_refuses_unmigrated_database(tmp_path, capsys):
    url = f"sqlite:///{(tmp_path / 'empty.db').as_posix()}"
    assert seed_cli(["--database-url", url]) == 2
    assert "alembic upgrade head" in capsys.readouterr().err
