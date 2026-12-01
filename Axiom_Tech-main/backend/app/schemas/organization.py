"""Organization schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import OrganizationType
from app.schemas.common import OrmBase


class OrganizationSortBy(str, enum.Enum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    NAME = "name"
    TYPE = "type"
    HEADQUARTERS_COUNTRY = "headquarters_country"


class OrganizationBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=512)
    type: OrganizationType = OrganizationType.OTHER
    website: str | None = Field(None, max_length=2048)
    industry_segment: str | None = Field(None, max_length=255)
    employee_count_range: str | None = Field(None, max_length=50)
    annual_revenue_range: str | None = Field(None, max_length=100)
    headquarters_country: str | None = Field(None, max_length=100)
    headquarters_state: str | None = Field(None, max_length=100)
    headquarters_city: str | None = Field(None, max_length=255)
    description: str | None = None


class OrganizationCreate(OrganizationBase):
    pass


class OrganizationUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=512)
    type: OrganizationType | None = None
    website: str | None = Field(None, max_length=2048)
    industry_segment: str | None = Field(None, max_length=255)
    employee_count_range: str | None = Field(None, max_length=50)
    annual_revenue_range: str | None = Field(None, max_length=100)
    headquarters_country: str | None = Field(None, max_length=100)
    headquarters_state: str | None = Field(None, max_length=100)
    headquarters_city: str | None = Field(None, max_length=255)
    description: str | None = None


class OrganizationRead(OrganizationBase, OrmBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
