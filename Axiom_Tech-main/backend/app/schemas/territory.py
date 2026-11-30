"""Territory schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import OrmBase


class TerritoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    region: str = Field(..., min_length=1, max_length=255)
    countries: list[str] = Field(default_factory=list)
    description: str | None = None
    is_active: bool = True


class TerritoryCreate(TerritoryBase):
    pass


class TerritoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    region: str | None = None
    countries: list[str] | None = None
    description: str | None = None
    is_active: bool | None = None


class TerritoryRead(TerritoryBase, OrmBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
