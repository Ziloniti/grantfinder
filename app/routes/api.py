"""Read-only REST API (JSON). Same services and database as the web views and AI tools.
There are no public write endpoints; changes go through the authenticated web forms."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.deps import get_db, get_today
from app.schemas.opportunity import MAX_DEADLINE_DAYS, OpportunitySearch
from app.services.opportunities import get_opportunity, pipeline_summary, search_opportunities, upcoming_deadlines
from app.services.programmes import list_programmes
from app.services.serializers import (
    opportunity_detail_dict,
    opportunity_summary_dict,
    programme_dict,
    search_result_dict,
)
from app.tools import DATA_NOTICE

router = APIRouter(prefix="/api/v1", tags=["read-only API"])


@router.get("/programmes")
def api_programmes(db: Session = Depends(get_db)) -> dict:
    rows = list_programmes(db)
    return {"items": [programme_dict(p, n) for p, n in rows], "count": len(rows), "total": len(rows)}


@router.get("/opportunities")
def api_opportunities(
    params: Annotated[OpportunitySearch, Query()],
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
) -> dict:
    """Search with validated filters, allowlisted sort and bounded page size (max 100)."""
    result = search_opportunities(db, params, today)
    return {"reference_date": today.isoformat(), "data_notice": DATA_NOTICE, **search_result_dict(result, today)}


@router.get("/opportunities/{opportunity_id}")
def api_opportunity(opportunity_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)) -> dict:
    opp = get_opportunity(db, opportunity_id)
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return opportunity_detail_dict(opp, today)


@router.get("/deadlines")
def api_deadlines(
    days: Annotated[int, Query(ge=0, le=MAX_DEADLINE_DAYS, description="Window in calendar days")] = 30,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
) -> dict:
    rows = upcoming_deadlines(db, today, days)
    return {
        "reference_date": today.isoformat(),
        "days": days,
        "count": len(rows),
        "items": [opportunity_summary_dict(o, today) for o in rows],
        "message": None if rows else "No fixed deadlines in this window.",
    }


@router.get("/summary")
def api_summary(db: Session = Depends(get_db), today: date = Depends(get_today)) -> dict:
    s = pipeline_summary(db, today)
    return {"reference_date": today.isoformat(), **s.__dict__}
