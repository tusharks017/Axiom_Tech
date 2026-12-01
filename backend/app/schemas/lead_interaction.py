"""LeadInteraction schemas."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import InteractionDirection, InteractionType
from app.schemas.common import OrmBase


class InteractionSortBy(str, enum.Enum):
    OCCURRED_AT = "occurred_at"
    CREATED_AT = "created_at"
    INTERACTION_TYPE = "interaction_type"


class LeadInteractionBase(BaseModel):
    representative_id: uuid.UUID | None = None
    interaction_type: InteractionType
    direction: InteractionDirection = InteractionDirection.SYSTEM
    subject: str | None = Field(None, max_length=512)
    content: str | None = None
    outcome: str | None = Field(None, max_length=512)
    sentiment_score: float | None = Field(None, ge=-1.0, le=1.0)
    duration_minutes: int | None = Field(None, ge=0)
    occurred_at: datetime | None = None


class LeadInteractionCreate(LeadInteractionBase):
    """Payload accepted by POST /api/leads/{lead_id}/interactions."""

    lead_id: uuid.UUID | None = None


class LeadInteractionRead(LeadInteractionBase, OrmBase):
    id: uuid.UUID
    lead_id: uuid.UUID
    occurred_at: datetime
    created_at: datetime
