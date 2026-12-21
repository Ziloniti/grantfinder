"""Shared validation helpers and user-friendly error formatting."""

from urllib.parse import urlparse

from pydantic import ValidationError

MAX_URL_LENGTH = 2048


def validate_http_url(value: str) -> str:
    """Accept only absolute http(s) URLs with a host; reject javascript:, data:, etc."""
    value = value.strip()
    if len(value) > MAX_URL_LENGTH:
        raise ValueError(f"Use at most {MAX_URL_LENGTH} characters.")
    if any(ch.isspace() for ch in value):
        raise ValueError("A web address cannot contain spaces.")
    parsed = urlparse(value)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a full web address starting with http:// or https://.")
    return value


def require_text(value: str) -> str:
    if not value or not value.strip():
        raise ValueError("This field cannot be empty.")
    return value.strip()


def check_range(value: int | None, low: int, high: int, label: str) -> int | None:
    if value is not None and not (low <= value <= high):
        raise ValueError(f"{label} must be between {low} and {high}.")
    return value


_FRIENDLY = {
    "missing": "This field is required.",
    "int_parsing": "Enter a whole number.",
    "int_from_float": "Enter a whole number.",
    "int_type": "Enter a whole number.",
    "date_parsing": "Enter a valid date (YYYY-MM-DD).",
    "date_from_datetime_parsing": "Enter a valid date (YYYY-MM-DD).",
    "date_from_datetime_inexact": "Enter a valid date (YYYY-MM-DD).",
    "date_type": "Enter a valid date (YYYY-MM-DD).",
    "enum": "Choose one of the listed options.",
    "literal_error": "Choose one of the listed options.",
    "string_type": "Enter text.",
    "extra_forbidden": "Unexpected field.",
}


def blank_to_none(raw: dict, keep_text: tuple[str, ...] = ()) -> dict:
    """Form fields arrive as strings; an empty optional field means 'not given' (NULL).
    Required text fields listed in keep_text stay as '' so they get a clear 'cannot be empty' message."""
    return {
        k: (None if isinstance(v, str) and v.strip() == "" and k not in keep_text else v)
        for k, v in raw.items()
    }


def field_errors(exc: ValidationError) -> dict[str, str]:
    """Map a Pydantic ValidationError to {field_name: friendly message} (first error per field)."""
    errors: dict[str, str] = {}
    for err in exc.errors():
        field = str(err["loc"][0]) if err["loc"] else "__all__"
        if field in errors:
            continue
        kind = err["type"]
        if kind == "value_error":
            message = str(err["msg"]).removeprefix("Value error, ")
        elif kind == "string_too_long":
            message = f"Use at most {err['ctx']['max_length']} characters."
        else:
            message = _FRIENDLY.get(kind, str(err["msg"]))
        errors[field] = message
    return errors
