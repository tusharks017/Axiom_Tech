"""Analytics overview schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CountByKey(BaseModel):
    key: str
    count: int


class StageMetrics(BaseModel):
    stage: str
    count: int
    total_value: float


class AnalyticsOverviewResponse(BaseModel):
    """Structured overview metrics aggregated directly from PostgreSQL."""

    # Core entity totals
    total_leads: int
    total_organizations: int
    total_representatives: int
    available_representatives: int
    total_opportunities: int
    total_interactions: int

    # Pipeline financial metrics
    total_estimated_lead_value: float
    total_pipeline_value: float
    won_pipeline_value: float
    lead_conversion_rate: float = Field(
        ...,
        description="Fraction of non-duplicate leads in CONVERTED status (0.0 - 1.0)",
    )

    # Breakdowns
    leads_by_status: list[CountByKey]
    leads_by_priority: list[CountByKey]
    leads_by_source: list[CountByKey]
    leads_by_therapeutic_area: list[CountByKey]
    opportunities_by_stage: list[StageMetrics]

    # AI/ML placeholders (populated once ML phases are implemented)
    avg_ai_qualification_score: float | None = None
    avg_ai_conversion_probability: float | None = None
