"""Territory model — geographic sales regions."""

from __future__ import annotations

from sqlalchemy import Boolean, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Territory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "territories"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    region: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    countries: Mapped[dict | list] = mapped_column(
        JSON, nullable=False, server_default="[]",
        comment="JSON array of ISO-3166 country codes",
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── relationships ──
    representatives: Mapped[list["Representative"]] = relationship(
        "Representative", back_populates="territory",
    )

    def __repr__(self) -> str:
        return f"<Territory {self.name}>"
