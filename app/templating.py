"""Jinja2 environment and display helpers (formatting, labels, safe links)."""

from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from fastapi.templating import Jinja2Templates

from app.auth import csrf_token, current_admin, pop_flash
from app.models import Opportunity
from app.services.opportunities import days_remaining, deadline_state
from app.services.serializers import FUNDING_BASIS_TEXT

TEMPLATE_DIR = Path(__file__).parent / "templates"

LABELS = {
    # status
    "discovered": "Discovered", "evaluating": "Evaluating", "selected": "Selected",
    "preparing": "Preparing", "submitted": "Submitted", "accepted": "Accepted",
    "rejected": "Rejected", "not_pursuing": "Not pursuing",
    # deadline type / state
    "fixed": "Fixed date", "rolling": "Rolling", "unknown": "Unknown",
    "upcoming": "Upcoming", "expired": "Expired", "open": "Open (upcoming or rolling)",
    # funding basis
    "per_applicant": "Per applicant", "consortium": "Per consortium",
    # consortium requirement
    "solo_allowed": "Single applicant allowed", "consortium_required": "Consortium required",
}


def label(value) -> str:
    raw = getattr(value, "value", value)
    if raw is None:
        return "Unknown"
    return LABELS.get(str(raw), str(raw).replace("_", " ").capitalize())


def eur(amount: int | None) -> str:
    return "Unknown" if amount is None else f"€{amount:,}".replace(",", "\u202f")


def fmt_date(d: date | None) -> str:
    return "—" if d is None else d.strftime("%d %b %Y")


def deadline_text(opp: Opportunity, today: date) -> str:
    state = deadline_state(opp, today)
    if state == "rolling":
        return "Rolling: no fixed deadline"
    if state == "unknown":
        return "Deadline unknown"
    days = days_remaining(opp, today)
    if days == 0:
        return "Closes today"
    if days > 0:
        return f"in {days} day{'s' if days != 1 else ''}"
    return f"closed {-days} day{'s' if days != -1 else ''} ago"


def trl_text(opp: Opportunity) -> str:
    if opp.trl_min is None and opp.trl_max is None:
        return "Unknown"
    lo = "?" if opp.trl_min is None else opp.trl_min
    hi = "?" if opp.trl_max is None else opp.trl_max
    return f"TRL {lo}–{hi}"


def safe_url(url: str | None) -> str | None:
    """Only http(s) links are rendered as links (defence in depth; input is validated too)."""
    if not url:
        return None
    return url if urlparse(url).scheme.lower() in ("http", "https") else None


templates = Jinja2Templates(directory=str(TEMPLATE_DIR))
templates.env.filters.update(label=label, eur=eur, fmt_date=fmt_date, safe_url=safe_url)
templates.env.globals.update(
    deadline_text=deadline_text,
    deadline_state=deadline_state,
    trl_text=trl_text,
    funding_basis_text=FUNDING_BASIS_TEXT,
    current_admin=current_admin,
    csrf_token=csrf_token,
    pop_flash=pop_flash,
)
