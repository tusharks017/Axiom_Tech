"""Structured responses for lead enrichment and duplicate detection."""

from __future__ import annotations

import enum
import uuid

from pydantic import BaseModel, Field

from app.models.enums import OrganizationType, PurchaseIntent
from app.schemas.assignment import AssignmentRecommendationResponse
from app.schemas.genai import NextActionResponse
from app.schemas.lead import LeadDetail


class BusinessPotential(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class LeadEnrichment(BaseModel):
    organization_name: str | None = None
    organization_type: OrganizationType | None = None
    location: str | None = None
    therapeutic_area: str | None = None
    product_interest: list[str] = Field(default_factory=list)
    department: str | None = None
    purchase_intent: PurchaseIntent | None = None
    engagement_indicators: list[str] = Field(default_factory=list)
    business_potential: BusinessPotential


class DuplicateCheckResult(BaseModel):
    duplicate_detected: bool
    confidence: float = Field(ge=0, le=1)
    matched_lead_id: uuid.UUID | None = None
    matching_reasons: list[str] = Field(default_factory=list)


class QualificationTier(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ScoreFactor(BaseModel):
    feature: str
    label: str
    value: str | float | int | bool | None = None
    impact: float


class LeadScoreResponse(BaseModel):
    lead_id: uuid.UUID
    score: float = Field(ge=0, le=100)
    qualification: QualificationTier
    model_confidence: float = Field(ge=0, le=1)
    class_probabilities: dict[str, float] = Field(default_factory=dict)
    top_positive_factors: list[ScoreFactor] = Field(default_factory=list)
    top_negative_factors: list[ScoreFactor] = Field(default_factory=list)
    summary: str
    model_name: str


class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ConversionFactor(BaseModel):
    feature: str
    label: str
    value: str | float | int | bool | None = None
    impact: float
    direction: str


class ConversionPredictionResponse(BaseModel):
    lead_id: uuid.UUID
    conversion_probability: float = Field(ge=0, le=1)
    conversion_percentage: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    top_factors: list[ConversionFactor] = Field(default_factory=list)
    model_name: str


class LeadPipelineResponse(BaseModel):
    """Unified output of the end-to-end Lead Intelligence Pipeline."""

    lead: LeadDetail
    enrichment: LeadEnrichment
    duplicate_check: DuplicateCheckResult
    score: LeadScoreResponse
    conversion: ConversionPredictionResponse
    recommendations: AssignmentRecommendationResponse
    next_action: NextActionResponse | None = None
