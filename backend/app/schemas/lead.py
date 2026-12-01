"""Lead schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import (
    LeadPriority,
    LeadSource,
    LeadStatus,
    PurchaseIntent,
    PurchaseTimeline,
)
from app.schemas.common import OrmBase
from app.schemas.organization import OrganizationRead
from app.schemas.product import ProductRead


class LeadSortBy(str, enum.Enum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    ESTIMATED_VALUE = "estimated_value"
    STATUS = "status"
    PRIORITY = "priority"
    ENGAGEMENT_SCORE = "engagement_score"


class LeadBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=255)
    last_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(None, max_length=50)
    job_title: str | None = Field(None, max_length=255)
    department: str | None = Field(None, max_length=255)
    linkedin_url: str | None = Field(None, max_length=2048)

    organization_id: uuid.UUID | None = None

    country: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    city: str | None = Field(None, max_length=255)

    source: LeadSource = LeadSource.OTHER
    therapeutic_area: str | None = Field(None, max_length=255)
    purchase_intent: PurchaseIntent | None = None
    purchase_timeline: PurchaseTimeline | None = None
    estimated_value: float | None = Field(None, ge=0)

    consent_marketing: bool = False
    consent_data_processing: bool = False

    notes: str | None = None


class LeadCreate(LeadBase):
    priority: LeadPriority = LeadPriority.MEDIUM
    product_ids: list[uuid.UUID] = Field(default_factory=list)


class LeadUpdate(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=255)
    last_name: str | None = Field(None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=50)
    job_title: str | None = Field(None, max_length=255)
    department: str | None = Field(None, max_length=255)
    linkedin_url: str | None = Field(None, max_length=2048)
    organization_id: uuid.UUID | None = None
    country: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    city: str | None = Field(None, max_length=255)
    source: LeadSource | None = None
    status: LeadStatus | None = None
    priority: LeadPriority | None = None
    therapeutic_area: str | None = Field(None, max_length=255)
    purchase_intent: PurchaseIntent | None = None
    purchase_timeline: PurchaseTimeline | None = None
    estimated_value: float | None = Field(None, ge=0)
    consent_marketing: bool | None = None
    consent_data_processing: bool | None = None
    notes: str | None = None
    product_ids: list[uuid.UUID] | None = None


class LeadRead(LeadBase, OrmBase):
    id: uuid.UUID
    status: LeadStatus
    priority: LeadPriority
    engagement_score: float | None
    last_engagement_at: datetime | None
    ai_qualification_score: float | None
    ai_conversion_probability: float | None
    ai_score_explanation: dict | None
    ai_recommended_actions: list | dict | None
    consent_date: datetime | None
    assigned_representative_id: uuid.UUID | None
    duplicate_of_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class AssignedRepresentativeSummary(OrmBase):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str | None = None
    email: str | None = None
    territory_id: uuid.UUID | None = None
    is_available: bool


class LeadDetail(LeadRead):
    """Extended lead representation including linked entities."""

    organization: OrganizationRead | None = None
    products: list[ProductRead] = Field(default_factory=list)
    assigned_representative_summary: AssignedRepresentativeSummary | None = None


class LeadBrief(OrmBase):
    """Lightweight projection for list views."""

    id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    job_title: str | None = None
    organization_id: uuid.UUID | None = None
    organization_name: str | None = None
    country: str | None = None
    source: LeadSource
    status: LeadStatus
    priority: LeadPriority
    therapeutic_area: str | None
    estimated_value: float | None = None
    ai_qualification_score: float | None
    ai_conversion_probability: float | None
    assigned_representative_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
