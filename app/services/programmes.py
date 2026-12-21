"""Programme queries and validated writes. Programmes are never deleted in V1."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Opportunity, Programme
from app.schemas.opportunity import InputValidationError
from app.schemas.programme import ProgrammeInput, validate_programme_input


def list_programmes(session: Session) -> list[tuple[Programme, int]]:
    """All programmes with their number of opportunities, ordered by name."""
    stmt = (
        select(Programme, func.count(Opportunity.id))
        .outerjoin(Opportunity)
        .group_by(Programme.id)
        .order_by(func.lower(Programme.name))
    )
    return [(p, n) for p, n in session.execute(stmt)]


def get_programme(session: Session, programme_id: int) -> Programme | None:
    return session.get(Programme, programme_id)


def _check_unique_name(session: Session, data: ProgrammeInput, current_id: int | None) -> None:
    clash = session.scalar(
        select(Programme.id).where(func.lower(Programme.name) == data.name.lower())
    )
    if clash is not None and clash != current_id:
        raise InputValidationError({"name": "A programme with this name already exists."})


def create_programme(session: Session, raw: dict) -> Programme:
    data = validate_programme_input(raw)
    _check_unique_name(session, data, None)
    programme = Programme(**data.model_dump())
    session.add(programme)
    session.commit()
    return programme


def update_programme(session: Session, programme: Programme, raw: dict) -> Programme:
    data = validate_programme_input(raw)
    _check_unique_name(session, data, programme.id)
    for name, value in data.model_dump().items():
        setattr(programme, name, value)
    session.commit()
    return programme
