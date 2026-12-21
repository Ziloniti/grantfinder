"""Public (read-only) HTML views: dashboard, opportunity list and detail, programmes."""

from datetime import date
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.deps import get_db, get_today
from app.models import ConsortiumRequirement, FundingBasis, OpportunityStatus
from app.schemas.common import field_errors
from app.schemas.opportunity import OpportunitySearch
from app.services.opportunities import (
    get_opportunity,
    pipeline_summary,
    search_opportunities,
    upcoming_deadlines,
)
from app.services.programmes import list_programmes
from app.templating import templates

router = APIRouter()

FILTER_FIELDS = (
    "q", "programme_id", "status", "deadline_state", "deadline_within_days", "min_funding_eur",
    "funding_basis", "trl", "consortium_requirement", "min_relevance", "sort",
)
SORT_OPTIONS = [
    ("deadline", "Deadline (soonest open first)"),
    ("-deadline", "Deadline (latest first)"),
    ("-relevance", "Relevance (high to low)"),
    ("relevance", "Relevance (low to high)"),
    ("-funding", "Max funding (high to low)"),
    ("funding", "Max funding (low to high)"),
    ("title", "Title (A–Z)"),
    ("-updated", "Recently updated"),
]


def render(request: Request, name: str, context: dict, status_code: int = 200):
    return templates.TemplateResponse(request, name, context, status_code=status_code)


@router.get("/")
def dashboard(request: Request, db: Session = Depends(get_db), today: date = Depends(get_today)):
    return render(request, "dashboard.html", {
        "summary": pipeline_summary(db, today),
        "upcoming": upcoming_deadlines(db, today, days=30),
        "statuses": list(OpportunityStatus),
        "today": today,
    })


@router.get("/opportunities")
def opportunity_list(request: Request, db: Session = Depends(get_db), today: date = Depends(get_today)):
    qp = request.query_params
    raw: dict = {}
    for name in FILTER_FIELDS:
        if name == "status":
            values = [v for v in qp.getlist("status") if v]
            if values:
                raw["status"] = values
        elif qp.get(name, "").strip():
            raw[name] = qp.get(name).strip()
    page = qp.get("page", "1")

    filter_errors: dict[str, str] = {}
    try:
        params = OpportunitySearch(**raw, page=page)
    except ValidationError as exc:
        filter_errors = field_errors(exc)
        for bad in filter_errors:
            raw.pop(bad, None)
        params = OpportunitySearch(**raw)

    result = search_opportunities(db, params, today)
    base_query = urlencode([(k, v) for k, vals in raw.items() for v in (vals if isinstance(vals, list) else [vals])])
    return render(request, "opportunities/list.html", {
        "result": result,
        "params": params,
        "selected": raw,
        "filter_errors": filter_errors,
        "base_query": base_query,
        "has_filters": any(k != "sort" for k in raw),
        "programmes": [p for p, _ in list_programmes(db)],
        "statuses": list(OpportunityStatus),
        "funding_bases": list(FundingBasis),
        "consortium_options": list(ConsortiumRequirement),
        "sort_options": SORT_OPTIONS,
        "today": today,
    })


@router.get("/opportunities/{opportunity_id:int}")
def opportunity_detail(opportunity_id: int, request: Request, db: Session = Depends(get_db),
                       today: date = Depends(get_today)):
    opp = get_opportunity(db, opportunity_id)
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return render(request, "opportunities/detail.html", {"opp": opp, "today": today})


@router.get("/programmes")
def programme_list(request: Request, db: Session = Depends(get_db)):
    return render(request, "programmes/list.html", {"programmes": list_programmes(db)})
