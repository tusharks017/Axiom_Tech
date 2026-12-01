"""Lead conversion probability prediction service backed by calibrated XGBoost + SHAP."""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import NotFoundError
from app.models.enums import InteractionDirection, InteractionType
from app.models.lead import Lead
from app.schemas.lead_intelligence import (
    ConversionFactor,
    ConversionPredictionResponse,
    RiskLevel,
)
from app.services.lead_scoring_service import _build_lead_feature_dict

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ml.predict_conversion import predict_conversion  # noqa: E402
from ml.predict_scoring import predict_lead_score  # noqa: E402


def _build_conversion_feature_dict(lead: Lead) -> dict[str, Any]:
    """Combine base lead features, upstream lead_score, and interaction aggregates."""
    features = _build_lead_feature_dict(lead)

    if lead.ai_qualification_score is not None:
        features["lead_score"] = float(lead.ai_qualification_score)
    else:
        features["lead_score"] = predict_lead_score(features)["score"]

    interactions = lead.interactions or []
    now = datetime.now(timezone.utc)
    created_at = lead.created_at
    if created_at is not None:
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        lead_age_days = max(7.0, (now - created_at).total_seconds() / 86400.0)
    else:
        lead_age_days = 30.0

    features["interaction_frequency"] = len(interactions) / (lead_age_days / 7.0)

    sentiments = [i.sentiment_score for i in interactions if i.sentiment_score is not None]
    features["avg_sentiment_score"] = (
        sum(sentiments) / len(sentiments) if sentiments else None
    )

    durations = [i.duration_minutes for i in interactions if i.duration_minutes is not None]
    features["avg_duration_minutes"] = (
        sum(durations) / len(durations) if durations else None
    )

    if interactions:
        inbound_count = sum(
            1 for i in interactions if i.direction == InteractionDirection.INBOUND
        )
        features["inbound_interaction_ratio"] = inbound_count / len(interactions)
    else:
        features["inbound_interaction_ratio"] = 0.0

    features["high_touch_interaction_count"] = sum(
        1
        for i in interactions
        if i.interaction_type
        in {InteractionType.DEMO, InteractionType.MEETING, InteractionType.CALL}
    )

    if lead.organization_id is not None:
        features["organization_id"] = str(lead.organization_id)

    return features


def predict_lead_conversion(
    db: Session,
    lead_id: uuid.UUID,
) -> ConversionPredictionResponse:
    """Predict calibrated conversion probability and SHAP drivers for a lead."""
    lead = (
        db.query(Lead)
        .options(
            joinedload(Lead.organization),
            selectinload(Lead.products),
            selectinload(Lead.interactions),
        )
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    features = _build_conversion_feature_dict(lead)
    result = predict_conversion(features)

    # Persist only ai_conversion_probability; preserve existing ai_qualification_score
    lead.ai_conversion_probability = result["conversion_probability"]
    db.commit()
    db.refresh(lead)

    return ConversionPredictionResponse(
        lead_id=lead.id,
        conversion_probability=result["conversion_probability"],
        conversion_percentage=result["conversion_percentage"],
        risk_level=RiskLevel(result["risk_level"]),
        top_factors=[ConversionFactor(**item) for item in result["top_factors"]],
        model_name=result["model_name"],
    )
