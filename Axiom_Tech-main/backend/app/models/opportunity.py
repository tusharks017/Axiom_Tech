"""Opportunity model — qualified deals being pursued."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import OpportunityStage


class Opportunity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    representative_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("representatives.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    stage: Mapped[OpportunityStage] = mapped_column(
        Enum(OpportunityStage, name="opportunity_stage", create_constraint=True),
        nullable=False,
        default=OpportunityStage.QUALIFICATION,
        index=True,
    )
    value: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="Deal value in USD",
    )
    probability: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="Win probability 0-1",
    )
    expected_close_date: Mapped[date | None] = mapped_column(
        Date, nullable=True,
    )
    actual_close_date: Mapped[date | None] = mapped_column(
        Date, nullable=True,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── relationships ──
    lead: Mapped["Lead"] = relationship("Lead", back_populates="opportunities")
    representative: Mapped["Representative"] = relationship(
        "Representative", back_populates="opportunities",
    )

    def __repr__(self) -> str:
        return f"<Opportunity '{self.title}' stage={self.stage.value}>"
