"""Search, deadline and summary services against the seeded demo data (REF_DATE = 2026-12-21)."""

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.models import ConsortiumRequirement, DeadlineType, Opportunity, OpportunityStatus
from app.schemas.opportunity import OpportunitySearch
from app.services.opportunities import (
    days_remaining,
    deadline_state,
    get_opportunity,
    pipeline_summary,
    search_opportunities,
    upcoming_deadlines,
)
from tests.conftest import REF_DATE


def titles(result) -> list[str]:
    return [o.title for o in result.items]


def search(session, **kwargs):
    return search_opportunities(session, OpportunitySearch(page_size=100, **kwargs), REF_DATE)


# ---------------------------------------------------------------- text and simple filters


def test_text_search_matches_title_and_description(seeded_session):
    assert titles(search(seeded_session, q="vision")) == ["Machine Vision Pilot Lines 2027"]


def test_text_search_matches_programme_name_case_insensitive(seeded_session):
    result = search(seeded_session, q="LUMEN")
    assert result.total == 3
    assert all(o.programme.name == "Lumen Collaborative Research Calls" for o in result.items)


def test_text_search_no_match_returns_empty(seeded_session):
    result = search(seeded_session, q="space tourism")
    assert result.total == 0 and result.items == []


def test_like_wildcards_are_escaped(seeded_session):
    assert search(seeded_session, q="%").total == 0
    assert search(seeded_session, q="_").total == 0


def test_programme_and_status_filters(seeded_session):
    aurora = search(seeded_session, q="aurora").items[0].programme_id
    result = search(seeded_session, programme_id=aurora)
    assert result.total == 4
    result = search(seeded_session, status=[OpportunityStatus.SUBMITTED, OpportunityStatus.ACCEPTED])
    assert sorted(titles(result)) == [
        "AI Adoption Grant for Manufacturers",
        "Aurora Spring Call (previous round)",
        "Lumen Joint Call (previous round)",
    ]


def test_consortium_and_relevance_filters(seeded_session):
    result = search(seeded_session, consortium_requirement=ConsortiumRequirement.CONSORTIUM_REQUIRED)
    assert result.total == 5
    result = search(seeded_session, min_relevance=9)
    assert sorted(titles(result)) == [
        "Automated Quality Inspection Retrofit",
        "Lumen Joint Call (previous round)",
        "Machine Vision Pilot Lines 2027",
    ]


# ---------------------------------------------------------------- TRL and funding (unknown handling)


def test_trl_filter_requires_known_range(seeded_session):
    result = search(seeded_session, trl=6)
    assert result.total == 9
    for o in result.items:
        assert o.trl_min is not None and o.trl_max is not None and o.trl_min <= 6 <= o.trl_max
    # Smart Factory (unknown), Circular Materials (4..unknown), and three with no TRL at all.
    assert result.excluded_unknown_trl == 5
    assert "unknown or incomplete TRL" in result.notes[0]


def test_demo_question_trl6_solo(seeded_session):
    result = search(seeded_session, trl=6, consortium_requirement=ConsortiumRequirement.SOLO_ALLOWED)
    assert sorted(titles(result)) == [
        "AI Adoption Grant for Manufacturers",
        "Aurora Spring Call (previous round)",
        "Automated Quality Inspection Retrofit",
        "Energy Efficiency in Manufacturing SMEs",
        "Machine Vision Pilot Lines 2027",
    ]
    assert result.excluded_unknown_trl == 3


def test_half_known_trl_range_never_matches(seeded_session):
    # Circular Materials has trl_min=4 and unknown trl_max: no positive claim for TRL 4.
    result = search(seeded_session, trl=4, q="circular")
    assert result.total == 0
    assert result.excluded_unknown_trl == 1


def test_min_funding_excludes_and_reports_unknown(seeded_session):
    result = search(seeded_session, min_funding_eur=500_000)
    assert result.total == 5
    assert all(o.funding_max_eur >= 500_000 for o in result.items)
    assert result.excluded_unknown_funding == 2


def test_funding_basis_filter(seeded_session):
    from app.models import FundingBasis

    result = search(seeded_session, funding_basis=FundingBasis.CONSORTIUM)
    assert {o.funding_basis for o in result.items} == {FundingBasis.CONSORTIUM}


# ---------------------------------------------------------------- deadline semantics


@pytest.mark.parametrize(
    "state,expected",
    [("expired", 4), ("upcoming", 10), ("open", 13), ("rolling", 3), ("unknown", 1)],
)
def test_deadline_state_filter(seeded_session, state, expected):
    assert search(seeded_session, deadline_state=state).total == expected


def test_upcoming_deadlines_window_is_inclusive_and_ordered(seeded_session):
    rows = upcoming_deadlines(seeded_session, REF_DATE, days=30)
    assert [o.title for o in rows] == [
        "AI Adoption Grant for Manufacturers",       # today
        "Machine Vision Pilot Lines 2027",           # +9
        "Automated Quality Inspection Retrofit",     # +16
        "Deep-Tech Seed Grant: Industrial AI",       # +23
        "Low-Waste Production Processes",            # +30 (limit day, included)
    ]
    assert [days_remaining(o, REF_DATE) for o in rows] == [0, 9, 16, 23, 30]
    assert all(o.deadline_type is DeadlineType.FIXED for o in rows)


def test_upcoming_deadlines_excludes_past_rolling_unknown(seeded_session):
    rows = upcoming_deadlines(seeded_session, REF_DATE, days=365)
    assert all(o.deadline >= REF_DATE for o in rows)
    assert "Researcher Mobility for Industry Partnerships" in [o.title for o in rows]  # +31
    assert "Researcher Mobility for Industry Partnerships" not in [
        o.title for o in upcoming_deadlines(seeded_session, REF_DATE, days=30)
    ]


def test_upcoming_deadlines_depend_on_reference_date(seeded_session):
    later = upcoming_deadlines(seeded_session, REF_DATE + timedelta(days=1), days=30)
    titles_later = [o.title for o in later]
    assert "AI Adoption Grant for Manufacturers" not in titles_later  # now expired
    assert "Researcher Mobility for Industry Partnerships" in titles_later  # now day +30


@pytest.mark.parametrize("days", [-1, 366])
def test_upcoming_deadlines_rejects_out_of_range_days(seeded_session, days):
    with pytest.raises(ValueError):
        upcoming_deadlines(seeded_session, REF_DATE, days=days)


def test_deadline_state_helper():
    o = Opportunity(deadline_type=DeadlineType.FIXED, deadline=REF_DATE)
    assert deadline_state(o, REF_DATE) == "upcoming"
    assert deadline_state(o, REF_DATE + timedelta(days=1)) == "expired"
    assert deadline_state(Opportunity(deadline_type=DeadlineType.ROLLING), REF_DATE) == "rolling"
    assert days_remaining(Opportunity(deadline_type=DeadlineType.UNKNOWN), REF_DATE) is None


# ---------------------------------------------------------------- sorting and paging


def test_default_sort_puts_open_deadlines_first_and_expired_last(seeded_session):
    result = search(seeded_session)
    states = [deadline_state(o, REF_DATE) for o in result.items]
    first_upcoming = [o.deadline for o in result.items if deadline_state(o, REF_DATE) == "upcoming"]
    assert first_upcoming == sorted(first_upcoming)
    assert states[:10] == ["upcoming"] * 10
    assert states[-4:] == ["expired"] * 4
    expired = [o.deadline for o in result.items[-4:]]
    assert expired == sorted(expired, reverse=True)


@pytest.mark.parametrize("sort", ["relevance", "-relevance", "title", "-title", "funding", "-funding",
                                  "-deadline", "updated", "-updated"])
def test_every_allowed_sort_works_and_keeps_nulls_last(seeded_session, sort):
    result = search(seeded_session, sort=sort)
    assert result.total == 18
    key = {"relevance": "relevance_score", "funding": "funding_max_eur", "-deadline": "deadline"}.get(
        sort.lstrip("-") if sort != "-deadline" else sort
    )
    if key:
        values = [getattr(o, key) for o in result.items]
        known = [v for v in values if v is not None]
        assert values[: len(known)] == known, "NULLs must come last"
        assert known == sorted(known, reverse=sort.startswith("-"))


def test_unknown_sort_rejected():
    with pytest.raises(Exception):
        OpportunitySearch(sort="id; DROP TABLE opportunities")


def test_pagination(seeded_session):
    result = search_opportunities(seeded_session, OpportunitySearch(page=4, page_size=5), REF_DATE)
    assert result.total == 18 and result.pages == 4 and len(result.items) == 3
    with pytest.raises(Exception):
        OpportunitySearch(page_size=1000)


# ---------------------------------------------------------------- details and summary


def test_get_opportunity_found_and_missing(seeded_session):
    first = seeded_session.scalars(select(Opportunity)).first()
    assert get_opportunity(seeded_session, first.id).title == first.title
    assert get_opportunity(seeded_session, 99_999) is None


def test_summary_figures_for_demo_data(seeded_session):
    s = pipeline_summary(seeded_session, REF_DATE)
    assert (s.total, s.open_calls, s.expired_calls, s.unknown_deadline, s.upcoming_30) == (18, 13, 4, 1, 5)
    assert s.active_pipeline == 12
    assert s.high_relevance_candidates == 3
    assert s.by_status == {
        "discovered": 6, "evaluating": 4, "selected": 1, "preparing": 1,
        "submitted": 2, "accepted": 1, "rejected": 1, "not_pursuing": 2,
    }
    assert sum(s.by_status.values()) == s.total


def test_summary_is_derived_from_current_records(seeded_session):
    before = pipeline_summary(seeded_session, REF_DATE)
    opp = seeded_session.scalar(select(Opportunity).where(Opportunity.title == "Scale-up Demonstrator Call"))
    opp.status = OpportunityStatus.SELECTED
    opp.deadline = REF_DATE + timedelta(days=5)
    seeded_session.commit()

    after = pipeline_summary(seeded_session, REF_DATE)
    assert after.by_status["selected"] == before.by_status["selected"] + 1
    assert after.by_status["discovered"] == before.by_status["discovered"] - 1
    assert after.upcoming_30 == before.upcoming_30 + 1


def test_empty_database_summary_and_search(db_session):
    s = pipeline_summary(db_session, date(2026, 12, 21))
    assert s.total == 0 and sum(s.by_status.values()) == 0
    assert search(db_session).items == []
