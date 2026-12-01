"""Business logic for consent-aware, lead-scoped GenAI assistance."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

from pydantic import BaseModel
from sqlalchemy.orm import Session

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from genai.assistant import generate_structured  # noqa: E402
from genai.tools import choose_next_action, get_lead_context  # noqa: E402
from app.core.exceptions import ConflictError  # noqa: E402
from app.services.common import record_audit_log  # noqa: E402
from app.schemas.genai import (  # noqa: E402
    ChatResponse,
    FollowUpEmailResponse,
    LeadSummaryResponse,
    MeetingBriefResponse,
    NextActionResponse,
)


class ReasoningOutput(BaseModel):
    reasoning: str


class EmailOutput(BaseModel):
    subject: str
    body: str


class SummaryOutput(BaseModel):
    summary: str


class MeetingBriefOutput(BaseModel):
    customer_background: str
    discussion_points: list[str]
    product_interest: list[str]
    previous_interactions: list[str]
    questions_to_ask: list[str]
    potential_objections: list[str]


class ChatOutput(BaseModel):
    answer: str


def _consented_context(db: Session, lead_id: uuid.UUID) -> dict:
    return get_lead_context(db, lead_id)


def summarize_lead(db: Session, lead_id: uuid.UUID) -> LeadSummaryResponse:
    context = _consented_context(db, lead_id)
    draft = generate_structured("summary", context, SummaryOutput)
    return LeadSummaryResponse(
        lead_id=lead_id,
        summary=draft.summary,
        risks=context["risks"],
    )


def recommend_next_action(db: Session, lead_id: uuid.UUID) -> NextActionResponse:
    context = _consented_context(db, lead_id)
    decision = choose_next_action(context)
    # No model call is made when consent or lifecycle rules prohibit outreach.
    if decision["action"] in {"WAIT", "ESCALATE"}:
        reasoning = decision["reason"]
    else:
        rationale = generate_structured(
            "next_action",
            {"lead": context, "rule_selected_action": decision},
            ReasoningOutput,
        )
        reasoning = rationale.reasoning
    record_audit_log(
        db,
        action="ai.recommendation_generated",
        entity_type="lead",
        entity_id=lead_id,
        new_values={"action": decision["action"], "channel": decision["channel"]},
    )
    db.commit()
    return NextActionResponse(
        lead_id=lead_id,
        action=decision["action"],
        channel=decision["channel"],
        timeline=decision["timeline"],
        reasoning=reasoning,
    )


def draft_follow_up(
    db: Session,
    lead_id: uuid.UUID,
    additional_context: str | None,
) -> FollowUpEmailResponse:
    context = get_lead_context(db, lead_id, include_contact_first_name=True)
    if not context["marketing_consent"]:
        raise ConflictError(
            "A follow-up email cannot be generated without marketing consent."
        )
    email_context = {
        key: context[key]
        for key in (
            "contact_first_name",
            "organization",
            "therapeutic_area",
            "product_interest",
            "previous_interactions",
        )
    }
    draft = generate_structured(
        "follow_up",
        {"lead": email_context, "user_context": additional_context},
        EmailOutput,
    )
    record_audit_log(
        db,
        action="ai.followup_generated",
        entity_type="lead",
        entity_id=lead_id,
        new_values={"subject": draft.subject},
    )
    db.commit()
    return FollowUpEmailResponse(
        lead_id=lead_id,
        subject=draft.subject,
        body=draft.body,
    )


def create_meeting_brief(db: Session, lead_id: uuid.UUID) -> MeetingBriefResponse:
    context = _consented_context(db, lead_id)
    brief = generate_structured("meeting_brief", context, MeetingBriefOutput)
    return MeetingBriefResponse(lead_id=lead_id, **brief.model_dump())


def answer_lead_question(
    db: Session,
    lead_id: uuid.UUID,
    question: str,
) -> ChatResponse:
    context = _consented_context(db, lead_id)
    answer = generate_structured(
        "chat",
        {"lead": context, "question": question},
        ChatOutput,
    )
    return ChatResponse(lead_id=lead_id, answer=answer.answer)
