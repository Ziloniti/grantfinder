"""Read-only AI tool functions (transport-independent).

These are the single implementation of the AI tools. The MCP adapter
(integrations/mcp_server.py) exposes them to Claude; they call the same
service layer and database as the web pages and the REST API. They never
write data and never accept SQL.
"""

from datetime import date, timedelta

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.demo_data import FICTIONAL_NOTE
from app.schemas.common import field_errors
from app.schemas.opportunity import MAX_DEADLINE_DAYS, OpportunitySearch
from app.services.opportunities import get_opportunity, search_opportunities, upcoming_deadlines
from app.services.programmes import list_programmes
from app.services.serializers import (
    opportunity_detail_dict,
    opportunity_summary_dict,
    programme_dict,
    search_result_dict,
)

DATA_NOTICE = (
    "Records come from the GrantFinder database. In this public demo all records are fictional. "
    "A database match is not confirmed eligibility; check the official source before applying."
)


class ToolInputError(ValueError):
    """Invalid tool arguments; the message is safe to show to the AI client."""


def _context(today: date) -> dict:
    return {"reference_date": today.isoformat(), "data_notice": DATA_NOTICE}


def search_opportunities_tool(session: Session, today: date, **filters) -> dict:
    args = {k: v for k, v in filters.items() if v is not None and v != ""}
    args.setdefault("page_size", 20)
    try:
        params = OpportunitySearch(**args)
    except ValidationError as exc:
        details = "; ".join(f"{k}: {v}" for k, v in field_errors(exc).items())
        raise ToolInputError(f"Invalid search parameters ({details}).") from exc
    result = search_opportunities(session, params, today)
    data = search_result_dict(result, today)
    if not result.total:
        data["message"] = "No stored opportunities match these filters. Do not suggest calls that are not listed."
    return {**_context(today), "filters_applied": params.model_dump(exclude_defaults=True, mode="json"), **data}


def get_opportunity_details_tool(session: Session, today: date, opportunity_id: int) -> dict:
    opp = get_opportunity(session, opportunity_id)
    if opp is None:
        return {**_context(today), "found": False,
                "message": f"No opportunity with ID {opportunity_id} exists in the database."}
    return {**_context(today), "found": True, "opportunity": opportunity_detail_dict(opp, today)}


def get_upcoming_deadlines_tool(session: Session, today: date, days: int = 30) -> dict:
    if not 0 <= days <= MAX_DEADLINE_DAYS:
        raise ToolInputError(f"days must be between 0 and {MAX_DEADLINE_DAYS}.")
    rows = upcoming_deadlines(session, today, days)
    data = {
        **_context(today),
        "window": {"from": today.isoformat(), "to": (today + timedelta(days=days)).isoformat(), "days": days},
        "count": len(rows),
        "items": [opportunity_summary_dict(o, today) for o in rows],
        "excluded": "Rolling, unknown and already expired deadlines are not included.",
    }
    if not rows:
        data["message"] = f"No fixed deadlines between {today.isoformat()} and {data['window']['to']}."
    return data


def list_programmes_tool(session: Session, today: date) -> dict:
    rows = list_programmes(session)
    return {**_context(today), "count": len(rows), "items": [programme_dict(p, n) for p, n in rows]}


__all__ = [
    "DATA_NOTICE", "FICTIONAL_NOTE", "ToolInputError", "get_opportunity_details_tool",
    "get_upcoming_deadlines_tool", "list_programmes_tool", "search_opportunities_tool",
]
