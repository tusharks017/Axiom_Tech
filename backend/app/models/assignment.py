"""Assignment model — tracks lead → representative assignments."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPrimaryKeyMixin
from app.models.enums import AssignmentMethod


class Assignment(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "assignments"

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
    assigned_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="NULL when assigned by the system / AI",
    )

    method: Mapped[AssignmentMethod] = mapped_column(
        Enum(AssignmentMethod, name="assignment_method", create_constraint=True),
        nullable=False,
        default=AssignmentMethod.MANUAL,
    )
    reason: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Human-readable explanation of why this rep was chosen",
    )
    ai_confidence_score: Mapped[float | None] = mapped_column(
        Float, nullable=True,
        comment="Model confidence for AI-based assignments 0-1",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── timestamps ──
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(),
    )
    unassigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # ── relationships ──
    lead: Mapped["Lead"] = relationship("Lead", back_populates="assignments")
    representative: Mapped["Representative"] = relationship(
        "Representative", back_populates="assignments",
    )
    assigned_by: Mapped["User | None"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<Assignment lead={self.lead_id} "
            f"rep={self.representative_id} "
            f"method={self.method.value}>"
        )
