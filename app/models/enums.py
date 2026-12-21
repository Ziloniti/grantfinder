"""Controlled vocabularies. Values are stored as lowercase strings with CHECK constraints."""

from enum import StrEnum


class DeadlineType(StrEnum):
    FIXED = "fixed"
    ROLLING = "rolling"
    UNKNOWN = "unknown"


class FundingBasis(StrEnum):
    PER_APPLICANT = "per_applicant"
    CONSORTIUM = "consortium"
    UNKNOWN = "unknown"


class ConsortiumRequirement(StrEnum):
    SOLO_ALLOWED = "solo_allowed"
    CONSORTIUM_REQUIRED = "consortium_required"
    UNKNOWN = "unknown"


class OpportunityStatus(StrEnum):
    """Internal application pipeline status (independent of the call's deadline)."""

    DISCOVERED = "discovered"
    EVALUATING = "evaluating"
    SELECTED = "selected"
    PREPARING = "preparing"
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    NOT_PURSUING = "not_pursuing"
