"""Server-side input rules: friendly field errors and nothing saved on invalid input."""

import pytest
from sqlalchemy import func, select

from app.models import Opportunity, Programme
from app.schemas.opportunity import InputValidationError, validate_opportunity_input
from app.services.opportunities import create_opportunity, update_opportunity
from app.services.programmes import create_programme, update_programme


def valid_form(programme_id: int = 1, **overrides) -> dict:
    """Shaped like an HTML form submission: every value is a string."""
    form = {
        "programme_id": str(programme_id),
        "title": "New call",
        "description": "",
        "source_url": "https://example.com/new",
        "deadline_type": "fixed",
        "deadline": "2027-03-01",
        "funding_max_eur": "100000",
        "funding_basis": "per_applicant",
        "funding_rate_pct": "70",
        "trl_min": "5",
        "trl_max": "7",
        "consortium_requirement": "solo_allowed",
        "status": "discovered",
        "relevance_score": "6",
        "next_action": "",
        "last_verified_at": "",
    }
    form.update(overrides)
    return form


def opportunity_count(session) -> int:
    return session.scalar(select(func.count()).select_from(Opportunity))


@pytest.mark.parametrize(
    "overrides,field,message",
    [
        ({"title": "   "}, "title", "This field cannot be empty."),
        ({"source_url": "javascript:alert(1)"}, "source_url", "starting with http:// or https://"),
        ({"source_url": "example.com/no-scheme"}, "source_url", "starting with http:// or https://"),
        ({"source_url": "https://exa mple.com"}, "source_url", "cannot contain spaces"),
        ({"funding_max_eur": "-5"}, "funding_max_eur", "cannot be negative"),
        ({"funding_max_eur": "12.5"}, "funding_max_eur", "Enter a whole number."),
        ({"funding_rate_pct": "101"}, "funding_rate_pct", "between 0 and 100"),
        ({"relevance_score": "11"}, "relevance_score", "between 1 and 10"),
        ({"relevance_score": "0"}, "relevance_score", "between 1 and 10"),
        ({"trl_min": "0"}, "trl_min", "between 1 and 9"),
        ({"trl_max": "10"}, "trl_max", "between 1 and 9"),
        ({"trl_min": "8", "trl_max": "4"}, "trl_max", "greater than or equal to minimum"),
        ({"deadline": ""}, "deadline", "A fixed deadline needs a date."),
        ({"deadline_type": "rolling"}, "deadline", "Leave the date empty"),
        ({"deadline": "31.12.2027"}, "deadline", "Enter a valid date"),
        ({"status": "won"}, "status", "Choose one of the listed options."),
        ({"programme_id": ""}, "programme_id", "Choose a programme."),
    ],
)
def test_invalid_input_gives_field_message(overrides, field, message):
    with pytest.raises(InputValidationError) as info:
        validate_opportunity_input(valid_form(**overrides))
    assert field in info.value.errors
    assert message in info.value.errors[field]


def test_multiple_errors_reported_together():
    with pytest.raises(InputValidationError) as info:
        validate_opportunity_input(valid_form(title="", relevance_score="99", source_url="ftp://x"))
    assert {"title", "relevance_score", "source_url"} <= set(info.value.errors)


def test_cross_field_errors_reported_with_other_errors():
    """Regression: TRL-order and deadline rules used to be checked only after all
    single-field rules passed, so users had to submit twice to see every error."""
    with pytest.raises(InputValidationError) as info:
        validate_opportunity_input(valid_form(relevance_score="15", trl_min="8", trl_max="3", deadline=""))
    assert set(info.value.errors) == {"relevance_score", "trl_max", "deadline"}


def test_cross_field_check_skipped_when_compared_field_invalid():
    with pytest.raises(InputValidationError) as info:
        validate_opportunity_input(valid_form(trl_min="abc", trl_max="3"))
    assert info.value.errors == {"trl_min": "Enter a whole number."}


def test_blank_optional_fields_become_unknown():
    data = validate_opportunity_input(
        valid_form(deadline_type="unknown", deadline="", funding_max_eur="", funding_rate_pct="",
                   trl_min="", trl_max="", relevance_score="")
    )
    assert data.deadline is None and data.funding_max_eur is None and data.trl_min is None
    assert data.relevance_score is None


def test_create_valid_opportunity(seeded_session):
    programme = seeded_session.scalars(select(Programme)).first()
    before = opportunity_count(seeded_session)
    opp = create_opportunity(seeded_session, valid_form(programme.id, title="  Trimmed title  "))
    assert opp.id is not None and opp.title == "Trimmed title"
    assert opportunity_count(seeded_session) == before + 1


def test_invalid_create_saves_nothing(seeded_session):
    before = opportunity_count(seeded_session)
    with pytest.raises(InputValidationError):
        create_opportunity(seeded_session, valid_form(1, relevance_score="42"))
    assert opportunity_count(seeded_session) == before


def test_nonexistent_programme_rejected(seeded_session):
    before = opportunity_count(seeded_session)
    with pytest.raises(InputValidationError) as info:
        create_opportunity(seeded_session, valid_form(9999))
    assert info.value.errors == {"programme_id": "Choose an existing programme."}
    assert opportunity_count(seeded_session) == before


def test_invalid_update_leaves_record_unchanged(seeded_session):
    opp = seeded_session.scalars(select(Opportunity)).first()
    original = (opp.title, opp.trl_min, opp.trl_max)
    with pytest.raises(InputValidationError):
        update_opportunity(seeded_session, opp, valid_form(opp.programme_id, title="Changed", trl_min="9",
                                                           trl_max="2"))
    seeded_session.expire_all()
    assert (opp.title, opp.trl_min, opp.trl_max) == original


def test_valid_update_changes_record(seeded_session):
    opp = seeded_session.scalars(select(Opportunity)).first()
    update_opportunity(seeded_session, opp, valid_form(opp.programme_id, title="Updated title",
                                                       deadline="2027-05-05"))
    seeded_session.expire_all()
    assert opp.title == "Updated title" and opp.deadline.isoformat() == "2027-05-05"


# ---------------------------------------------------------------- programmes


def test_programme_validation_and_uniqueness(seeded_session):
    with pytest.raises(InputValidationError) as info:
        create_programme(seeded_session, {"name": " ", "organisation": "", "website_url": "nope"})
    assert set(info.value.errors) == {"name", "organisation", "website_url"}

    existing = seeded_session.scalars(select(Programme)).first()
    with pytest.raises(InputValidationError) as info:
        create_programme(seeded_session, {"name": existing.name.upper(), "organisation": "X"})
    assert info.value.errors["name"] == "A programme with this name already exists."


def test_programme_create_and_update(seeded_session):
    p = create_programme(seeded_session, {"name": "New Programme", "organisation": "Org",
                                          "website_url": "", "description": ""})
    assert p.id and p.website_url is None
    update_programme(seeded_session, p, {"name": "New Programme", "organisation": "Org 2",
                                         "website_url": "https://example.com/p"})
    assert p.organisation == "Org 2"
