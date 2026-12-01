"""Product schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import OrmBase


class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=512)
    category: str | None = Field(None, max_length=255)
    therapeutic_area: str | None = Field(None, max_length=255)
    description: str | None = None
    sku: str | None = Field(None, max_length=100)
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=512)
    category: str | None = None
    therapeutic_area: str | None = None
    description: str | None = None
    sku: str | None = None
    is_active: bool | None = None


class ProductRead(ProductBase, OrmBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
