"""Opportunity input validation and search parameters."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.models import ConsortiumRequirement, DeadlineType, FundingBasis, OpportunityStatus
from app.schemas.common import (
    blank_to_none,
    check_range,
    field_errors,
    require_text,
    validate_http_url,
)


class InputValidationError(Exception):
    """Raised with {field: message} when user input breaks a rule. Nothing is saved."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(f"{k}: {v}" for k, v in errors.items()))
        self.errors = errors


class OpportunityInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    programme_id: int
    title: str = Field(max_length=300)
    description: str = Field(default="", max_length=5000)
    source_url: str
    deadline_type: DeadlineType = DeadlineType.UNKNOWN
    deadline: date | None = None
    funding_max_eur: int | None = None
    funding_basis: FundingBasis = FundingBasis.UNKNOWN
    funding_rate_pct: int | None = None
    trl_min: int | None = None
    trl_max: int | None = None
    consortium_requirement: ConsortiumRequirement = ConsortiumRequirement.UNKNOWN
    status: OpportunityStatus = OpportunityStatus.DISCOVERED
    relevance_score: int | None = None
    next_action: str | None = Field(default=None, max_length=1000)
    last_verified_at: date | None = None

    _title = field_validator("title")(require_text)
    _url = field_validator("source_url")(validate_http_url)

    @field_validator("funding_max_eur")
    @classmethod
    def _funding(cls, v: int | None) -> int | None:
        if v is not None and v < 0:
            raise ValueError("Funding cannot be negative. Leave it empty if unknown.")
        return v

    @field_validator("funding_rate_pct")
    @classmethod
    def _rate(cls, v: int | None) -> int | None:
        return check_range(v, 0, 100, "Funding rate (%)")

    @field_validator("trl_min", "trl_max")
    @classmethod
    def _trl(cls, v: int | None) -> int | None:
        return check_range(v, 1, 9, "TRL")

    @field_validator("relevance_score")
    @classmethod
    def _score(cls, v: int | None) -> int | None:
        return check_range(v, 1, 10, "Relevance score")


def _cross_field_errors(values: dict, invalid: set[str]) -> dict[str, str]:
    """Rules that compare two fields. They run even when other, unrelated fields are
    invalid, so the user sees every problem at once (skipped only if one of the two
    compared fields is itself invalid)."""
    errors: dict[str, str] = {}
    if not invalid & {"deadline_type", "deadline"}:
        is_fixed = str(values.get("deadline_type") or DeadlineType.UNKNOWN) == DeadlineType.FIXED
        has_date = values.get("deadline") is not None
        if is_fixed and not has_date:
            errors["deadline"] = "A fixed deadline needs a date."
        if not is_fixed and has_date:
            errors["deadline"] = "Leave the date empty for rolling or unknown deadlines, or choose 'fixed'."
    if not invalid & {"trl_min", "trl_max"}:
        low, high = values.get("trl_min"), values.get("trl_max")
        if low is not None and high is not None and int(low) > int(high):
            errors["trl_max"] = "Maximum TRL must be greater than or equal to minimum TRL."
    return errors


def validate_opportunity_input(raw: dict) -> OpportunityInput:
    """Validate raw input (form or dict). Empty strings mean 'not given'.
    Raises InputValidationError listing every invalid field."""
    cleaned = blank_to_none(raw, keep_text=("title", "source_url"))
    # Optional fields with a non-null default fall back to that default when not given.
    for key in ("description", "deadline_type", "funding_basis", "consortium_requirement", "status"):
        if cleaned.get(key) is None:
            cleaned.pop(key, None)
    try:
        data = OpportunityInput.model_validate(cleaned)
    except ValidationError as exc:
        errors = field_errors(exc)
        if "programme_id" in errors:
            errors["programme_id"] = "Choose a programme."
        for field, message in _cross_field_errors(cleaned, set(errors)).items():
            errors.setdefault(field, message)
        raise InputValidationError(errors) from exc
    errors = _cross_field_errors(data.model_dump(), set())
    if errors:
        raise InputValidationError(errors)
    return data


SortKey = Literal[
    "deadline", "-deadline", "relevance", "-relevance", "title", "-title",
    "funding", "-funding", "updated", "-updated",
]
DeadlineState = Literal["open", "upcoming", "expired", "rolling", "unknown"]

MAX_PAGE_SIZE = 100
MAX_DEADLINE_DAYS = 365


class OpportunitySearch(BaseModel):
    """Search/filter parameters shared by the web list, the REST API and the AI tools."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    q: str | None = Field(default=None, max_length=200, description="Text in title, description or programme.")
    programme_id: int | None = Field(default=None, ge=1)
    status: list[OpportunityStatus] | None = None
    deadline_state: DeadlineState | None = Field(
        default=None,
        description="open = fixed deadline today or later, or rolling; upcoming = fixed, today or later; "
        "expired = fixed, before today; rolling; unknown.",
    )
    deadline_within_days: int | None = Field(default=None, ge=0, le=MAX_DEADLINE_DAYS)
    min_funding_eur: int | None = Field(default=None, ge=0)
    funding_basis: FundingBasis | None = None
    trl: int | None = Field(default=None, ge=1, le=9, description="Call's TRL range must include this level.")
    consortium_requirement: ConsortiumRequirement | None = None
    min_relevance: int | None = Field(default=None, ge=1, le=10)
    sort: SortKey = "deadline"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=MAX_PAGE_SIZE)
