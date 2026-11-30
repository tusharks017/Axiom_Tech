"""LeadInteraction model — every touchpoint with a lead."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPrimaryKeyMixin
from app.models.enums import InteractionDirection, InteractionType


class LeadInteraction(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "lead_interactions"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    representative_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("representatives.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    interaction_type: Mapped[InteractionType] = mapped_column(
        Enum(InteractionType, name="interaction_type", create_constraint=True),
        nullable=False,
    )
    direction: Mapped[InteractionDirection] = mapped_column(
        Enum(InteractionDirection, name="interaction_direction", create_constraint=True),
        nullable=False,
        default=InteractionDirection.SYSTEM,
    )
    subject: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str | None] = mapped_column(
        String(512), nullable=True,
        comment="Brief result description, e.g. 'Scheduled follow-up demo'",
    )

    # ── optional analytics ──
    sentiment_score: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="NLP sentiment −1.0 … 1.0",
    )
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # ── timestamps ──
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(),
    )

    # ── relationships ──
    lead: Mapped["Lead"] = relationship("Lead", back_populates="interactions")
    representative: Mapped["Representative | None"] = relationship(
        "Representative", back_populates="interactions",
    )

    def __repr__(self) -> str:
        return f"<LeadInteraction {self.interaction_type.value} lead={self.lead_id}>"
