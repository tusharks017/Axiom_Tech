"""Organization model — companies / institutions that leads belong to."""

from __future__ import annotations

from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import OrganizationType


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    type: Mapped[OrganizationType] = mapped_column(
        Enum(OrganizationType, name="organization_type", create_constraint=True),
        nullable=False,
        default=OrganizationType.OTHER,
    )
    website: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    industry_segment: Mapped[str | None] = mapped_column(String(255), nullable=True)
    employee_count_range: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment='e.g. "1001-5000"',
    )
    annual_revenue_range: Mapped[str | None] = mapped_column(
        String(100), nullable=True, comment='e.g. "$100M-$500M"',
    )
    headquarters_country: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True,
    )
    headquarters_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    headquarters_city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── relationships ──
    leads: Mapped[list["Lead"]] = relationship("Lead", back_populates="organization")

    def __repr__(self) -> str:
        return f"<Organization {self.name}>"
