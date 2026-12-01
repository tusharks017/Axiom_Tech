"""Assignment schemas."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import AssignmentMethod
from app.models.enums import RepresentativeAvailabilityStatus
from app.schemas.common import OrmBase


class AssignmentBase(BaseModel):
    lead_id: uuid.UUID
    representative_id: uuid.UUID
    method: AssignmentMethod = AssignmentMethod.MANUAL
    reason: str | None = None


class AssignmentCreate(AssignmentBase):
    assigned_by_id: uuid.UUID | None = None
    ai_confidence_score: float | None = Field(None, ge=0, le=1)


class AssignmentRead(AssignmentBase, OrmBase):
    id: uuid.UUID
    assigned_by_id: uuid.UUID | None
    ai_confidence_score: float | None
    is_active: bool
    created_at: datetime
    unassigned_at: datetime | None


class AssignmentScoreBreakdown(BaseModel):
    territory: float
    therapeutic_specialization: float
    customer_segment: float
    availability: float
    workload: float
    relationship: float
    historical_performance: float


class AssignmentCandidate(BaseModel):
    representative_id: uuid.UUID
    representative_name: str
    territory_name: str | None = None
    match_score: int = Field(..., ge=0, le=100)
    score_breakdown: AssignmentScoreBreakdown
    reasons: list[str] = Field(default_factory=list)


class AssignmentRecommendationResponse(BaseModel):
    lead_id: uuid.UUID
    recommendations: list[AssignmentCandidate]
    excluded_representatives: list["ExcludedRepresentative"] = Field(default_factory=list)


class ExcludedRepresentative(BaseModel):
    representative_id: uuid.UUID
    name: str
    reason: str


class AssignmentRequest(BaseModel):
    representative_id: uuid.UUID | None = None
    override_unavailable: bool = False


class AssignmentResult(BaseModel):
    status: str = "ASSIGNED"
    assignment_id: uuid.UUID
    lead_id: uuid.UUID
    representative_id: uuid.UUID
    representative_name: str
    match_score: int = Field(..., ge=0, le=100)
    score_breakdown: AssignmentScoreBreakdown
    reasons: list[str] = Field(default_factory=list)
    method: AssignmentMethod
    assigned_at: datetime
    overrode_unavailability: bool


class UnassignedAssignmentResult(BaseModel):
    status: str = "UNASSIGNED"
    lead_id: uuid.UUID
    reason: str
    recommended_action: str = "Manager review required"


class BulkAssignmentResult(BaseModel):
    assigned: int
    unassigned: int
    results: list[AssignmentResult | UnassignedAssignmentResult]


class RepresentativeWorkload(BaseModel):
    representative_id: uuid.UUID
    representative_name: str
    active_leads: int
    max_active_leads: int
    remaining_capacity: int
    utilization_percent: float
    is_available: bool
    availability_status: RepresentativeAvailabilityStatus
    leave_start_date: date | None = None
    leave_end_date: date | None = None
    at_capacity: bool
