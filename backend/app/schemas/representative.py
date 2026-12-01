"""Representative schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import OrmBase
from app.schemas.territory import TerritoryRead
from app.models.enums import RepresentativeAvailabilityStatus


class RepresentativeSortBy(str, enum.Enum):
    CREATED_AT = "created_at"
    CURRENT_ACTIVE_LEADS = "current_active_leads"
    AVG_CONVERSION_RATE = "avg_conversion_rate"
    AVG_DEAL_SIZE = "avg_deal_size"
    TOTAL_DEALS_CLOSED = "total_deals_closed"
    YTD_REVENUE = "ytd_revenue"


class RepresentativeBase(BaseModel):
    territory_id: uuid.UUID | None = None
    therapeutic_areas: list[str] = Field(default_factory=list)
    customer_segments: list[str] = Field(default_factory=list)
    specializations: list[str] = Field(default_factory=list)
    max_active_leads: int = Field(default=50, ge=1)
    is_available: bool = True
    availability_status: RepresentativeAvailabilityStatus = RepresentativeAvailabilityStatus.AVAILABLE
    leave_start_date: date | None = None
    leave_end_date: date | None = None


class RepresentativeCreate(RepresentativeBase):
    user_id: uuid.UUID


class RepresentativeUpdate(BaseModel):
    territory_id: uuid.UUID | None = None
    therapeutic_areas: list[str] | None = None
    customer_segments: list[str] | None = None
    specializations: list[str] | None = None
    max_active_leads: int | None = Field(None, ge=1)
    is_available: bool | None = None
    availability_status: RepresentativeAvailabilityStatus | None = None
    leave_start_date: date | None = None
    leave_end_date: date | None = None


class RepresentativeRead(RepresentativeBase, OrmBase):
    id: uuid.UUID
    user_id: uuid.UUID
    current_active_leads: int
    avg_conversion_rate: float
    avg_deal_size: float
    avg_response_time_hours: float
    total_deals_closed: int
    ytd_revenue: float
    created_at: datetime
    updated_at: datetime


class RepresentativeDetail(RepresentativeRead):
    """Representative enriched with user identity and territory details."""

    full_name: str | None = None
    email: str | None = None
    user_is_active: bool | None = None
    territory: TerritoryRead | None = None
