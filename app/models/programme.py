from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, UTCDateTime, utcnow

if TYPE_CHECKING:
    from app.models.opportunity import Opportunity


class Programme(Base):
    """A funding programme (e.g. a national or EU instrument) that publishes calls."""

    __tablename__ = "programmes"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="name_not_blank"),
        CheckConstraint("length(trim(organisation)) > 0", name="organisation_not_blank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    organisation: Mapped[str] = mapped_column(String(200))
    website_url: Mapped[str | None] = mapped_column(String(2048))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)

    # No delete cascade: the database (ON DELETE RESTRICT) refuses to delete a
    # programme that still has opportunities; passive_deletes="all" stops the ORM
    # from trying to null the children's foreign keys first.
    opportunities: Mapped[list[Opportunity]] = relationship(
        back_populates="programme", passive_deletes="all"
    )

    def __repr__(self) -> str:
        return f"<Programme id={self.id} name={self.name!r}>"
