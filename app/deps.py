"""FastAPI dependencies shared by web routes and the REST API."""

from collections.abc import Iterator
from datetime import date

from fastapi import Request
from sqlalchemy.orm import Session

from app.timeutils import today_riga


def get_db(request: Request) -> Iterator[Session]:
    """One database session per request, from the app's own session factory."""
    with request.app.state.session_factory() as session:
        yield session


def get_today() -> date:
    """Business date (Europe/Riga). Overridden in tests for deterministic results."""
    return today_riga()
