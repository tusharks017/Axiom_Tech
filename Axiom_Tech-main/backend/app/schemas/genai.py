"""Structured request and response schemas for the GenAI sales copilot."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field


class LeadSummaryResponse(BaseModel):
    lead_id: uuid.UUID
    summary: str
    risks: list[str] = Field(default_factory=list)


class NextActionResponse(BaseModel):
    lead_id: uuid.UUID
    action: Literal["CALL", "EMAIL", "DEMO", "MEETING", "FOLLOW_UP", "ESCALATE", "WAIT"]
    channel: str
    timeline: str
    reasoning: str


class FollowUpRequest(BaseModel):
    context: str | None = Field(
        default=None,
        max_length=2000,
        description="Optional user-provided, non-confidential context for the email.",
    )


class FollowUpEmailResponse(BaseModel):
    lead_id: uuid.UUID
    subject: str
    body: str


class MeetingBriefResponse(BaseModel):
    lead_id: uuid.UUID
    customer_background: str
    discussion_points: list[str]
    product_interest: list[str]
    previous_interactions: list[str]
    questions_to_ask: list[str]
    potential_objections: list[str]


class ChatRequest(BaseModel):
    lead_id: uuid.UUID
    question: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    lead_id: uuid.UUID
    answer: str
