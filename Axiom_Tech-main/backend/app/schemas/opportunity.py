"""Opportunity schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import OpportunityStage
from app.schemas.common import OrmBase


class OpportunitySortBy(str, enum.Enum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    VALUE = "value"
    PROBABILITY = "probability"
    EXPECTED_CLOSE_DATE = "expected_close_date"
    STAGE = "stage"


class OpportunityBase(BaseModel):
    lead_id: uuid.UUID
    representative_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=512)
    stage: OpportunityStage = OpportunityStage.QUALIFICATION
    value: float | None = Field(None, ge=0)
    probability: float | None = Field(None, ge=0, le=1)
    expected_close_date: date | None = None
    notes: str | None = None


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=512)
    stage: OpportunityStage | None = None
    value: float | None = Field(None, ge=0)
    probability: float | None = Field(None, ge=0, le=1)
    expected_close_date: date | None = None
    actual_close_date: date | None = None
    notes: str | None = None


class OpportunityRead(OpportunityBase, OrmBase):
    id: uuid.UUID
    actual_close_date: date | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OpportunityDetail(OpportunityRead):
    """Opportunity enriched with lead and representative context."""

    lead_name: str | None = None
    lead_email: str | None = None
    organization_name: str | None = None
    representative_name: str | None = None
