"""Lead model — the central entity of the pipeline.

Includes the association table ``lead_products`` for the many-to-many
relationship between leads and products of interest.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    JSON,
    String,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import (
    LeadPriority,
    LeadSource,
    LeadStatus,
    PurchaseIntent,
    PurchaseTimeline,
)


# ── many-to-many association table ──────────────────────────────────────────

lead_products = Table(
    "lead_products",
    Base.metadata,
    Column(
        "lead_id",
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "product_id",
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


# ── Lead ────────────────────────────────────────────────────────────────────

class Lead(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "leads"

    # ── contact ──
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    # ── organization link ──
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── geography ──
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # ── classification ──
    source: Mapped[LeadSource] = mapped_column(
        Enum(LeadSource, name="lead_source", create_constraint=True),
        nullable=False,
        default=LeadSource.OTHER,
    )
    status: Mapped[LeadStatus] = mapped_column(
        Enum(LeadStatus, name="lead_status", create_constraint=True),
        nullable=False,
        default=LeadStatus.NEW,
        index=True,
    )
    priority: Mapped[LeadPriority] = mapped_column(
        Enum(LeadPriority, name="lead_priority", create_constraint=True),
        nullable=False,
        default=LeadPriority.MEDIUM,
    )

    # ── pharma-specific ──
    therapeutic_area: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True,
    )
    purchase_intent: Mapped[PurchaseIntent | None] = mapped_column(
        Enum(PurchaseIntent, name="purchase_intent", create_constraint=True),
        nullable=True,
    )
    purchase_timeline: Mapped[PurchaseTimeline | None] = mapped_column(
        Enum(PurchaseTimeline, name="purchase_timeline", create_constraint=True),
        nullable=True,
    )
    estimated_value: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="Estimated deal value in USD",
    )

    # ── engagement ──
    engagement_score: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="Composite engagement score 0-100",
    )
    last_engagement_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # ── AI-computed fields (written by ML services, never by users) ──
    ai_qualification_score: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="ML qualification score 0-100",
    )
    ai_conversion_probability: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="ML predicted probability 0-1",
    )
    ai_score_explanation: Mapped[dict | None] = mapped_column(
        JSON, nullable=True,
        comment="SHAP values / feature importance JSON",
    )
    ai_recommended_actions: Mapped[dict | list | None] = mapped_column(
        JSON, nullable=True,
        comment="Next-best-action recommendations from AI",
    )

    # ── consent & compliance ──
    consent_marketing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_data_processing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # ── assignment ──
    assigned_representative_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("representatives.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── duplicate tracking ──
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="SET NULL"),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── relationships ──
    organization: Mapped["Organization | None"] = relationship(
        "Organization", back_populates="leads",
    )
    assigned_representative: Mapped["Representative | None"] = relationship(
        "Representative", foreign_keys=[assigned_representative_id],
    )
    duplicate_of: Mapped["Lead | None"] = relationship(
        "Lead", remote_side="Lead.id", foreign_keys=[duplicate_of_id],
    )
    products: Mapped[list["Product"]] = relationship(
        "Product", secondary=lead_products, back_populates="leads",
    )
    interactions: Mapped[list["LeadInteraction"]] = relationship(
        "LeadInteraction", back_populates="lead",
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        "Assignment", back_populates="lead",
    )
    opportunities: Mapped[list["Opportunity"]] = relationship(
        "Opportunity", back_populates="lead",
    )

    # ── composite indexes ──
    __table_args__ = (
        Index("ix_leads_status_priority", "status", "priority"),
        Index("ix_leads_therapeutic_country", "therapeutic_area", "country"),
    )

    def __repr__(self) -> str:
        return f"<Lead {self.first_name} {self.last_name} status={self.status.value}>"
