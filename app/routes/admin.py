"""Login/logout and authenticated create/edit forms.

Every state-changing route checks (1) an administrator session and (2) a CSRF
token, on the server. Hiding buttons in the UI is not relied on for security.
"""

from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.auth import (
    CSRF_FIELD,
    SESSION_ADMIN_KEY,
    client_key,
    csrf_token,
    csrf_valid,
    flash,
    require_admin,
    safe_next,
    verify_credentials,
)
from app.deps import get_db, get_today
from app.models import ConsortiumRequirement, DeadlineType, FundingBasis, OpportunityStatus
from app.schemas.opportunity import InputValidationError
from app.services.opportunities import create_opportunity, get_opportunity, update_opportunity
from app.services.programmes import create_programme, get_programme, list_programmes, update_programme
from app.templating import templates

router = APIRouter()

OPPORTUNITY_FIELDS = (
    "programme_id", "title", "description", "source_url", "deadline_type", "deadline",
    "funding_max_eur", "funding_basis", "funding_rate_pct", "trl_min", "trl_max",
    "consortium_requirement", "status", "relevance_score", "next_action", "last_verified_at",
)
PROGRAMME_FIELDS = ("name", "organisation", "website_url", "description")


def render(request: Request, name: str, context: dict, status_code: int = 200):
    return templates.TemplateResponse(request, name, context, status_code=status_code)


async def read_form(request: Request, fields: tuple[str, ...]) -> dict[str, str]:
    """Read the posted form, enforce CSRF, and keep only known fields."""
    form = await request.form()
    if not csrf_valid(request, form.get(CSRF_FIELD)):
        raise HTTPException(status_code=403, detail="Your session expired or the form is invalid. Reload and try again.")
    return {name: str(form.get(name, "")) for name in fields}


# ---------------------------------------------------------------- login / logout


@router.get("/login")
def login_form(request: Request, next: str = "/"):
    return render(request, "login.html", {"next": safe_next(next), "error": None, "username": ""})


@router.post("/login")
async def login(request: Request):
    settings = request.app.state.settings
    throttle = request.app.state.login_throttle
    form = await request.form()
    username = str(form.get("username", ""))
    next_url = safe_next(str(form.get("next", "/")))

    def fail(message: str, status: int):
        return render(request, "login.html", {"next": next_url, "error": message, "username": username}, status)

    if not csrf_valid(request, form.get(CSRF_FIELD)):
        return fail("Your session expired. Please try again.", 403)
    if not settings.login_enabled:
        return fail("Administrator login is not configured on this server.", 503)

    key = client_key(request)
    wait = throttle.retry_after(key)
    if wait:
        minutes = -(-wait // 60)
        return fail(f"Too many failed attempts. Try again in {minutes} minute(s).", 429)

    if not verify_credentials(username, str(form.get("password", "")), settings.admin_username,
                              settings.admin_password_hash):
        throttle.record_failure(key)
        return fail("Incorrect username or password.", 400)

    throttle.reset(key)
    request.session.clear()  # new session on login (prevents session fixation)
    request.session[SESSION_ADMIN_KEY] = settings.admin_username
    csrf_token(request)
    flash(request, "Signed in.")
    return RedirectResponse(next_url, status_code=303)


@router.post("/logout")
async def logout(request: Request):
    form = await request.form()
    if not csrf_valid(request, form.get(CSRF_FIELD)):
        raise HTTPException(status_code=403, detail="Invalid form. Reload and try again.")
    request.session.clear()
    return RedirectResponse("/", status_code=303)


# ---------------------------------------------------------------- opportunities


def opportunity_form_context(db: Session, values: dict, errors: dict, mode: str, opp=None) -> dict:
    return {
        "values": values,
        "errors": errors,
        "mode": mode,
        "opp": opp,
        "programmes": [p for p, _ in list_programmes(db)],
        "deadline_types": list(DeadlineType),
        "funding_bases": list(FundingBasis),
        "consortium_options": list(ConsortiumRequirement),
        "statuses": list(OpportunityStatus),
    }


def opportunity_values(opp) -> dict[str, str]:
    values = {}
    for name in OPPORTUNITY_FIELDS:
        value = getattr(opp, name)
        value = getattr(value, "value", value)
        values[name] = "" if value is None else (value.isoformat() if isinstance(value, date) else str(value))
    return values


@router.get("/opportunities/new")
def new_opportunity_form(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    values = {"deadline_type": "fixed", "funding_basis": "unknown", "consortium_requirement": "unknown",
              "status": "discovered"}
    return render(request, "opportunities/form.html", opportunity_form_context(db, values, {}, "new"))


@router.post("/opportunities/new")
async def create_opportunity_submit(request: Request, db: Session = Depends(get_db),
                                    _: str = Depends(require_admin)):
    values = await read_form(request, OPPORTUNITY_FIELDS)
    try:
        opp = create_opportunity(db, values)
    except InputValidationError as exc:
        db.rollback()
        return render(request, "opportunities/form.html",
                      opportunity_form_context(db, values, exc.errors, "new"), status_code=400)
    flash(request, "Opportunity created.")
    return RedirectResponse(f"/opportunities/{opp.id}", status_code=303)


@router.get("/opportunities/{opportunity_id:int}/edit")
def edit_opportunity_form(opportunity_id: int, request: Request, db: Session = Depends(get_db),
                          _: str = Depends(require_admin)):
    opp = get_opportunity(db, opportunity_id)
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return render(request, "opportunities/form.html",
                  opportunity_form_context(db, opportunity_values(opp), {}, "edit", opp))


@router.post("/opportunities/{opportunity_id:int}/edit")
async def edit_opportunity_submit(opportunity_id: int, request: Request, db: Session = Depends(get_db),
                                  today: date = Depends(get_today), _: str = Depends(require_admin)):
    opp = get_opportunity(db, opportunity_id)
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    values = await read_form(request, OPPORTUNITY_FIELDS)
    try:
        update_opportunity(db, opp, values)
    except InputValidationError as exc:
        db.rollback()
        return render(request, "opportunities/form.html",
                      opportunity_form_context(db, values, exc.errors, "edit", opp), status_code=400)
    flash(request, "Changes saved.")
    return RedirectResponse(f"/opportunities/{opp.id}", status_code=303)


# ---------------------------------------------------------------- programmes


@router.get("/programmes/new")
def new_programme_form(request: Request, _: str = Depends(require_admin)):
    return render(request, "programmes/form.html", {"values": {}, "errors": {}, "mode": "new", "programme": None})


@router.post("/programmes/new")
async def create_programme_submit(request: Request, db: Session = Depends(get_db),
                                  _: str = Depends(require_admin)):
    values = await read_form(request, PROGRAMME_FIELDS)
    try:
        create_programme(db, values)
    except InputValidationError as exc:
        db.rollback()
        return render(request, "programmes/form.html",
                      {"values": values, "errors": exc.errors, "mode": "new", "programme": None}, 400)
    flash(request, "Programme created.")
    return RedirectResponse("/programmes", status_code=303)


@router.get("/programmes/{programme_id:int}/edit")
def edit_programme_form(programme_id: int, request: Request, db: Session = Depends(get_db),
                        _: str = Depends(require_admin)):
    programme = get_programme(db, programme_id)
    if programme is None:
        raise HTTPException(status_code=404, detail="Programme not found")
    values = {n: getattr(programme, n) or "" for n in PROGRAMME_FIELDS}
    return render(request, "programmes/form.html",
                  {"values": values, "errors": {}, "mode": "edit", "programme": programme})


@router.post("/programmes/{programme_id:int}/edit")
async def edit_programme_submit(programme_id: int, request: Request, db: Session = Depends(get_db),
                                _: str = Depends(require_admin)):
    programme = get_programme(db, programme_id)
    if programme is None:
        raise HTTPException(status_code=404, detail="Programme not found")
    values = await read_form(request, PROGRAMME_FIELDS)
    try:
        update_programme(db, programme, values)
    except InputValidationError as exc:
        db.rollback()
        return render(request, "programmes/form.html",
                      {"values": values, "errors": exc.errors, "mode": "edit", "programme": programme}, 400)
    flash(request, "Programme saved.")
    return RedirectResponse("/programmes", status_code=303)


def login_redirect(request: Request) -> RedirectResponse:
    target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    return RedirectResponse(f"/login?next={quote(target)}", status_code=303)
