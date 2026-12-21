from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, UTCDateTime, utcnow
from app.models.enums import (
    ConsortiumRequirement,
    DeadlineType,
    FundingBasis,
    OpportunityStatus,
)
from app.models.programme import Programme


def _enum(enum_cls: type[StrEnum], name: str) -> Enum:
    """Store enum *values* as VARCHAR with a CHECK constraint (portable, readable)."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )


class Opportunity(Base):
    """A specific funding call / opportunity belonging to one programme.

    Unknown facts are NULL (or the explicit 'unknown' enum value), never a fake zero.
    """

    __tablename__ = "opportunities"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="title_not_blank"),
        CheckConstraint(
            "(deadline_type = 'fixed' AND deadline IS NOT NULL)"
            " OR (deadline_type != 'fixed' AND deadline IS NULL)",
            name="deadline_matches_type",
        ),
        CheckConstraint("funding_max_eur IS NULL OR funding_max_eur >= 0", name="funding_nonnegative"),
        CheckConstraint(
            "funding_rate_pct IS NULL OR (funding_rate_pct BETWEEN 0 AND 100)",
            name="funding_rate_range",
        ),
        CheckConstraint("trl_min IS NULL OR (trl_min BETWEEN 1 AND 9)", name="trl_min_range"),
        CheckConstraint("trl_max IS NULL OR (trl_max BETWEEN 1 AND 9)", name="trl_max_range"),
        CheckConstraint(
            "trl_min IS NULL OR trl_max IS NULL OR trl_min <= trl_max", name="trl_order"
        ),
        CheckConstraint(
            "relevance_score IS NULL OR (relevance_score BETWEEN 1 AND 10)",
            name="relevance_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    programme_id: Mapped[int] = mapped_column(
        ForeignKey("programmes.id", ondelete="RESTRICT"), index=True
    )
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    source_url: Mapped[str] = mapped_column(String(2048))

    deadline: Mapped[date | None] = mapped_column(Date, index=True)
    deadline_type: Mapped[DeadlineType] = mapped_column(
        _enum(DeadlineType, "deadline_type"), default=DeadlineType.UNKNOWN
    )

    # Whole euros (exact integer, no binary floats). NULL = unknown.
    funding_max_eur: Mapped[int | None] = mapped_column(Integer)
    funding_basis: Mapped[FundingBasis] = mapped_column(
        _enum(FundingBasis, "funding_basis"), default=FundingBasis.UNKNOWN
    )
    # Whole percent 0–100. NULL = unknown.
    funding_rate_pct: Mapped[int | None] = mapped_column(Integer)

    trl_min: Mapped[int | None] = mapped_column(Integer)
    trl_max: Mapped[int | None] = mapped_column(Integer)
    consortium_requirement: Mapped[ConsortiumRequirement] = mapped_column(
        _enum(ConsortiumRequirement, "consortium_requirement"),
        default=ConsortiumRequirement.UNKNOWN,
    )

    status: Mapped[OpportunityStatus] = mapped_column(
        _enum(OpportunityStatus, "opportunity_status"),
        default=OpportunityStatus.DISCOVERED,
        index=True,
    )
    relevance_score: Mapped[int | None] = mapped_column(Integer, index=True)
    next_action: Mapped[str | None] = mapped_column(Text)
    last_verified_at: Mapped[date | None] = mapped_column(Date)

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)

    programme: Mapped[Programme] = relationship(back_populates="opportunities")

    def __repr__(self) -> str:
        return f"<Opportunity id={self.id} title={self.title!r}>"
