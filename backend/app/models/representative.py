"""Representative model — sales rep profile and performance."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Boolean, Date, Enum, Float, ForeignKey, Integer, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import RepresentativeAvailabilityStatus


class Representative(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "representatives"

    # ── identity ──
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    territory_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("territories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── expertise ──
    therapeutic_areas: Mapped[dict | list] = mapped_column(
        JSON, nullable=False, server_default="[]",
        comment='e.g. ["oncology","immunology"]',
    )
    customer_segments: Mapped[dict | list] = mapped_column(
        JSON, nullable=False, server_default="[]",
        comment='e.g. ["hospital","biotech"]',
    )
    specializations: Mapped[dict | list] = mapped_column(
        JSON, nullable=False, server_default="[]",
        comment="Free-form list of product / domain specializations",
    )

    # ── workload & availability ──
    max_active_leads: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    current_active_leads: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    availability_status: Mapped[RepresentativeAvailabilityStatus] = mapped_column(
        Enum(
            RepresentativeAvailabilityStatus,
            name="representative_availability_status",
            create_constraint=True,
        ),
        default=RepresentativeAvailabilityStatus.AVAILABLE,
        nullable=False,
    )
    leave_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    leave_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # ── historical performance ──
    avg_conversion_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_deal_size: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_response_time_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_deals_closed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ytd_revenue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # ── relationships ──
    user: Mapped["User"] = relationship("User", back_populates="representative")
    territory: Mapped["Territory | None"] = relationship(
        "Territory", back_populates="representatives",
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        "Assignment", back_populates="representative",
    )
    interactions: Mapped[list["LeadInteraction"]] = relationship(
        "LeadInteraction", back_populates="representative",
    )
    opportunities: Mapped[list["Opportunity"]] = relationship(
        "Opportunity", back_populates="representative",
    )

    def __repr__(self) -> str:
        return f"<Representative user_id={self.user_id}>"
