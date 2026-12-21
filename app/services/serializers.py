"""JSON-ready representations shared by the REST API and the AI tools."""

from datetime import date

from app.demo_data import FICTIONAL_NOTE
from app.models import Opportunity, Programme
from app.services.opportunities import SearchResult, days_remaining, deadline_state

FUNDING_BASIS_TEXT = {
    "per_applicant": "maximum per applicant",
    "consortium": "maximum for the whole consortium",
    "unknown": "basis unknown",
}


def programme_dict(p: Programme, opportunity_count: int | None = None) -> dict:
    data = {
        "id": p.id,
        "name": p.name,
        "organisation": p.organisation,
        "website_url": p.website_url,
        "description": p.description,
    }
    if opportunity_count is not None:
        data["opportunity_count"] = opportunity_count
    return data


def opportunity_summary_dict(o: Opportunity, today: date) -> dict:
    return {
        "id": o.id,
        "title": o.title,
        "programme": o.programme.name,
        "deadline": o.deadline.isoformat() if o.deadline else None,
        "deadline_type": o.deadline_type.value,
        "deadline_state": deadline_state(o, today),
        "days_remaining": days_remaining(o, today),
        "funding_max_eur": o.funding_max_eur,
        "funding_basis": o.funding_basis.value,
        "trl_min": o.trl_min,
        "trl_max": o.trl_max,
        "consortium_requirement": o.consortium_requirement.value,
        "status": o.status.value,
        "relevance_score": o.relevance_score,
        "source_url": o.source_url,
    }


def opportunity_detail_dict(o: Opportunity, today: date) -> dict:
    data = opportunity_summary_dict(o, today)
    data.update(
        {
            "programme_id": o.programme_id,
            "programme_organisation": o.programme.organisation,
            "description": o.description,
            "funding_basis_explained": FUNDING_BASIS_TEXT[o.funding_basis.value],
            "funding_rate_pct": o.funding_rate_pct,
            "next_action": o.next_action,
            "last_verified_at": o.last_verified_at.isoformat() if o.last_verified_at else None,
            "verification_status": "verified" if o.last_verified_at else "not verified",
            "is_fictional_demo_data": FICTIONAL_NOTE in (o.description or ""),
            "created_at": o.created_at.isoformat(),
            "updated_at": o.updated_at.isoformat(),
        }
    )
    return data


def search_result_dict(result: SearchResult, today: date) -> dict:
    return {
        "items": [opportunity_summary_dict(o, today) for o in result.items],
        "count": len(result.items),
        "total": result.total,
        "page": result.page,
        "page_size": result.page_size,
        "pages": result.pages,
        "excluded_unknown_trl": result.excluded_unknown_trl,
        "excluded_unknown_funding": result.excluded_unknown_funding,
        "notes": result.notes,
        "message": None if result.total else "No stored opportunities match these filters.",
    }
