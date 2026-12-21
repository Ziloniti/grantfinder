"""Opportunity queries (search, details, deadlines, summary) and validated writes."""

from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.sql.elements import ColumnElement

from app.models import DeadlineType, Opportunity, OpportunityStatus, Programme
from app.schemas.opportunity import (
    MAX_DEADLINE_DAYS,
    InputValidationError,
    OpportunityInput,
    OpportunitySearch,
    validate_opportunity_input,
)

# Pipeline statuses that still need attention (the rest are final or dropped).
ACTIVE_STATUSES = (
    OpportunityStatus.DISCOVERED,
    OpportunityStatus.EVALUATING,
    OpportunityStatus.SELECTED,
    OpportunityStatus.PREPARING,
)
HIGH_RELEVANCE_MIN = 8


# ---------------------------------------------------------------- deadline semantics


def deadline_state(opp: Opportunity, today: date) -> str:
    """upcoming | expired | rolling | unknown. A fixed deadline today counts as upcoming."""
    if opp.deadline_type is DeadlineType.FIXED and opp.deadline is not None:
        return "upcoming" if opp.deadline >= today else "expired"
    return opp.deadline_type.value


def days_remaining(opp: Opportunity, today: date) -> int | None:
    if opp.deadline_type is DeadlineType.FIXED and opp.deadline is not None:
        return (opp.deadline - today).days
    return None


def _is_fixed() -> ColumnElement[bool]:
    return Opportunity.deadline_type == DeadlineType.FIXED


def _deadline_state_clause(state: str, today: date) -> ColumnElement[bool]:
    if state == "upcoming":
        return and_(_is_fixed(), Opportunity.deadline >= today)
    if state == "expired":
        return and_(_is_fixed(), Opportunity.deadline < today)
    if state == "open":
        return or_(
            and_(_is_fixed(), Opportunity.deadline >= today),
            Opportunity.deadline_type == DeadlineType.ROLLING,
        )
    if state == "rolling":
        return Opportunity.deadline_type == DeadlineType.ROLLING
    return Opportunity.deadline_type == DeadlineType.UNKNOWN


def _not_expired(today: date) -> ColumnElement[bool]:
    return or_(~_is_fixed(), Opportunity.deadline >= today)


# ---------------------------------------------------------------- search


@dataclass
class SearchResult:
    items: list[Opportunity]
    total: int
    page: int
    page_size: int
    # Records that matched every other filter but were left out because the
    # value needed for the TRL / funding filter is unknown (NULL).
    excluded_unknown_trl: int = 0
    excluded_unknown_funding: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def pages(self) -> int:
        return max(1, -(-self.total // self.page_size))


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _base_conditions(params: OpportunitySearch, today: date) -> list[ColumnElement[bool]]:
    """All filters except TRL and minimum funding (those are handled separately
    so the number of records excluded because of unknown values can be reported)."""
    conds: list[ColumnElement[bool]] = []
    if params.q:
        pattern = f"%{_escape_like(params.q.lower())}%"
        conds.append(
            or_(
                func.lower(Opportunity.title).like(pattern, escape="\\"),
                func.lower(Opportunity.description).like(pattern, escape="\\"),
                func.lower(Programme.name).like(pattern, escape="\\"),
                func.lower(Programme.organisation).like(pattern, escape="\\"),
            )
        )
    if params.programme_id is not None:
        conds.append(Opportunity.programme_id == params.programme_id)
    if params.status:
        conds.append(Opportunity.status.in_(params.status))
    if params.deadline_state:
        conds.append(_deadline_state_clause(params.deadline_state, today))
    if params.deadline_within_days is not None:
        conds.append(
            and_(
                _is_fixed(),
                Opportunity.deadline >= today,
                Opportunity.deadline <= today + timedelta(days=params.deadline_within_days),
            )
        )
    if params.funding_basis is not None:
        conds.append(Opportunity.funding_basis == params.funding_basis)
    if params.consortium_requirement is not None:
        conds.append(Opportunity.consortium_requirement == params.consortium_requirement)
    if params.min_relevance is not None:
        conds.append(Opportunity.relevance_score >= params.min_relevance)
    return conds


def _trl_match(trl: int) -> ColumnElement[bool]:
    # Rule: a positive TRL match needs BOTH bounds known. Half-known or unknown
    # ranges never match (they are counted in excluded_unknown_trl instead).
    return and_(
        Opportunity.trl_min.is_not(None),
        Opportunity.trl_max.is_not(None),
        Opportunity.trl_min <= trl,
        Opportunity.trl_max >= trl,
    )


def _trl_unknown() -> ColumnElement[bool]:
    return or_(Opportunity.trl_min.is_(None), Opportunity.trl_max.is_(None))


def _order_by(sort: str, today: date) -> list:
    if sort == "deadline":
        # Soonest open deadline first, then rolling, unknown, and finally expired (most recent first).
        bucket = case(
            (and_(_is_fixed(), Opportunity.deadline >= today), 0),
            (Opportunity.deadline_type == DeadlineType.ROLLING, 1),
            (Opportunity.deadline_type == DeadlineType.UNKNOWN, 2),
            else_=3,
        )
        upcoming_date = case((Opportunity.deadline >= today, Opportunity.deadline), else_=None)
        return [bucket, upcoming_date.asc(), Opportunity.deadline.desc(), Opportunity.id]
    column = {
        "deadline": Opportunity.deadline,
        "relevance": Opportunity.relevance_score,
        "title": func.lower(Opportunity.title),
        "funding": Opportunity.funding_max_eur,
        "updated": Opportunity.updated_at,
    }[sort.lstrip("-")]
    direction = column.desc() if sort.startswith("-") else column.asc()
    return [direction.nulls_last(), Opportunity.id]


def search_opportunities(session: Session, params: OpportunitySearch, today: date) -> SearchResult:
    base = _base_conditions(params, today)
    trl_cond = _trl_match(params.trl) if params.trl is not None else None
    funding_cond = (
        and_(Opportunity.funding_max_eur.is_not(None), Opportunity.funding_max_eur >= params.min_funding_eur)
        if params.min_funding_eur is not None
        else None
    )
    conds = [*base, *(c for c in (trl_cond, funding_cond) if c is not None)]

    def count(where: list[ColumnElement[bool]]) -> int:
        stmt = (
            select(func.count(Opportunity.id))
            .select_from(Opportunity)
            .join(Opportunity.programme)
            .where(*where)
        )
        return session.scalar(stmt) or 0

    total = count(conds)
    items = list(
        session.scalars(
            select(Opportunity)
            .join(Opportunity.programme)
            .options(joinedload(Opportunity.programme))
            .where(*conds)
            .order_by(*_order_by(params.sort, today))
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
    )

    result = SearchResult(items=items, total=total, page=params.page, page_size=params.page_size)
    if trl_cond is not None:
        others = [*base, *([funding_cond] if funding_cond is not None else [])]
        result.excluded_unknown_trl = count([*others, _trl_unknown()])
        if result.excluded_unknown_trl:
            result.notes.append(
                f"{result.excluded_unknown_trl} otherwise matching record(s) have an unknown or "
                "incomplete TRL range and were not counted as a TRL match."
            )
    if funding_cond is not None:
        others = [*base, *([trl_cond] if trl_cond is not None else [])]
        result.excluded_unknown_funding = count([*others, Opportunity.funding_max_eur.is_(None)])
        if result.excluded_unknown_funding:
            result.notes.append(
                f"{result.excluded_unknown_funding} otherwise matching record(s) have unknown "
                "maximum funding and were not counted as a funding match."
            )
    return result


# ---------------------------------------------------------------- details and deadlines


def get_opportunity(session: Session, opportunity_id: int) -> Opportunity | None:
    return session.scalar(
        select(Opportunity)
        .options(joinedload(Opportunity.programme))
        .where(Opportunity.id == opportunity_id)
    )


def upcoming_deadlines(session: Session, today: date, days: int = 30) -> list[Opportunity]:
    """Fixed deadlines from today through today + days (inclusive), soonest first.
    Rolling, unknown and expired deadlines are never included."""
    if not 0 <= days <= MAX_DEADLINE_DAYS:
        raise ValueError(f"days must be between 0 and {MAX_DEADLINE_DAYS}")
    return list(
        session.scalars(
            select(Opportunity)
            .options(joinedload(Opportunity.programme))
            .where(
                _is_fixed(),
                Opportunity.deadline >= today,
                Opportunity.deadline <= today + timedelta(days=days),
            )
            .order_by(Opportunity.deadline, Opportunity.id)
        )
    )


# ---------------------------------------------------------------- summary


@dataclass
class Summary:
    total: int
    open_calls: int
    expired_calls: int
    unknown_deadline: int
    upcoming_30: int
    active_pipeline: int
    high_relevance_candidates: int
    by_status: dict[str, int]


def pipeline_summary(session: Session, today: date) -> Summary:
    """Dashboard figures, computed from the current database (nothing hard-coded).
    No funding totals: amounts have different bases (per applicant vs consortium)
    and unknown values, so adding them up would be misleading."""

    def count(*where: ColumnElement[bool]) -> int:
        return session.scalar(select(func.count(Opportunity.id)).where(*where)) or 0

    by_status = {s.value: 0 for s in OpportunityStatus}
    for status, n in session.execute(
        select(Opportunity.status, func.count(Opportunity.id)).group_by(Opportunity.status)
    ):
        by_status[status.value] = n

    active = Opportunity.status.in_(ACTIVE_STATUSES)
    return Summary(
        total=count(),
        open_calls=count(_deadline_state_clause("open", today)),
        expired_calls=count(_deadline_state_clause("expired", today)),
        unknown_deadline=count(_deadline_state_clause("unknown", today)),
        upcoming_30=count(_is_fixed(), Opportunity.deadline >= today,
                          Opportunity.deadline <= today + timedelta(days=30)),
        active_pipeline=count(active, _not_expired(today)),
        high_relevance_candidates=count(
            active, _not_expired(today), Opportunity.relevance_score >= HIGH_RELEVANCE_MIN
        ),
        by_status=by_status,
    )


# ---------------------------------------------------------------- writes (admin only, enforced by routes)


def _apply(opp: Opportunity, data: OpportunityInput) -> None:
    for name, value in data.model_dump().items():
        setattr(opp, name, value)


def _check_programme(session: Session, programme_id: int) -> None:
    if session.get(Programme, programme_id) is None:
        raise InputValidationError({"programme_id": "Choose an existing programme."})


def create_opportunity(session: Session, raw: dict) -> Opportunity:
    data = validate_opportunity_input(raw)
    _check_programme(session, data.programme_id)
    opp = Opportunity()
    _apply(opp, data)
    session.add(opp)
    session.commit()
    return opp


def update_opportunity(session: Session, opp: Opportunity, raw: dict) -> Opportunity:
    data = validate_opportunity_input(raw)
    _check_programme(session, data.programme_id)
    _apply(opp, data)
    session.commit()
    return opp
