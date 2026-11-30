"""Product model — pharmaceutical / life-science products."""

from __future__ import annotations

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "products"

    name: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True,
        comment="High-level category, e.g. Biologics, Small Molecule, Device",
    )
    therapeutic_area: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sku: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── relationships ──
    leads: Mapped[list["Lead"]] = relationship(
        "Lead",
        secondary="lead_products",
        back_populates="products",
    )

    def __repr__(self) -> str:
        return f"<Product {self.name}>"
