"""Lead-scoped GenAI sales copilot endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.genai import (
    ChatRequest,
    ChatResponse,
    FollowUpEmailResponse,
    FollowUpRequest,
    LeadSummaryResponse,
    MeetingBriefResponse,
    NextActionResponse,
)
from app.services import genai_service
from genai.tools import authorize_lead_access

router = APIRouter(prefix="/ai", tags=["AI copilot"])


def _authorize(db: Session, lead_id: uuid.UUID, user: User) -> None:
    authorize_lead_access(db, lead_id, user)


@router.post("/leads/{lead_id}/summary", response_model=LeadSummaryResponse)
def lead_summary(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LeadSummaryResponse:
    _authorize(db, lead_id, current_user)
    return genai_service.summarize_lead(db, lead_id)


@router.post("/leads/{lead_id}/next-action", response_model=NextActionResponse)
def lead_next_action(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NextActionResponse:
    _authorize(db, lead_id, current_user)
    return genai_service.recommend_next_action(db, lead_id)


@router.post("/leads/{lead_id}/follow-up", response_model=FollowUpEmailResponse)
def lead_follow_up(
    lead_id: uuid.UUID,
    payload: FollowUpRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FollowUpEmailResponse:
    _authorize(db, lead_id, current_user)
    return genai_service.draft_follow_up(
        db,
        lead_id,
        payload.context if payload else None,
    )


@router.post("/leads/{lead_id}/meeting-brief", response_model=MeetingBriefResponse)
def lead_meeting_brief(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MeetingBriefResponse:
    _authorize(db, lead_id, current_user)
    return genai_service.create_meeting_brief(db, lead_id)


@router.post("/chat", response_model=ChatResponse)
def copilot_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    _authorize(db, payload.lead_id, current_user)
    return genai_service.answer_lead_question(
        db,
        payload.lead_id,
        payload.question,
    )
