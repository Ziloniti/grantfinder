from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.schemas.common import blank_to_none, field_errors, require_text, validate_http_url
from app.schemas.opportunity import InputValidationError


class ProgrammeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(max_length=200)
    organisation: str = Field(max_length=200)
    website_url: str | None = None
    description: str = Field(default="", max_length=5000)

    _name = field_validator("name", "organisation")(require_text)

    @field_validator("website_url")
    @classmethod
    def _url(cls, v: str | None) -> str | None:
        return None if v is None else validate_http_url(v)


def validate_programme_input(raw: dict) -> ProgrammeInput:
    cleaned = blank_to_none(raw, keep_text=("name", "organisation"))
    if cleaned.get("description") is None:
        cleaned.pop("description", None)
    try:
        return ProgrammeInput.model_validate(cleaned)
    except ValidationError as exc:
        raise InputValidationError(field_errors(exc)) from exc
