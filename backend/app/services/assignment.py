"""Explainable, rule-based lead-to-representative assignment."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.assignment import Assignment
from app.models.enums import (
    AssignmentMethod,
    LeadPriority,
    LeadStatus,
    RepresentativeAvailabilityStatus,
)
from app.models.lead import Lead
from app.models.lead_interaction import LeadInteraction
from app.models.representative import Representative
from app.models.user import User
from app.schemas.assignment import (
    AssignmentCandidate,
    AssignmentRecommendationResponse,
    AssignmentRequest,
    AssignmentResult,
    AssignmentScoreBreakdown,
    BulkAssignmentResult,
    ExcludedRepresentative,
    RepresentativeWorkload,
    UnassignedAssignmentResult,
)
from app.services.common import record_audit_log

_SCORE_WEIGHTS = {
    "territory": 20.0,
    "therapeutic_specialization": 25.0,
    "customer_segment": 15.0,
    "availability": 10.0,
    "workload": 15.0,
    "relationship": 5.0,
    "historical_performance": 10.0,
}

# Keep these weights in one place so the deterministic routing policy can be
# tuned without scattering constants through the scoring implementation.
ASSIGNMENT_WEIGHTS = _SCORE_WEIGHTS


def _refresh_stale_capacity_counter(db: Session, rep: Representative) -> None:
    """Correct a cached full-capacity counter from assignment history.

    Older data can retain a representative's previous counter after a deal is
    closed.  A representative reported at capacity is only truly full when the
    active assignment rows confirm it.  We intentionally leave non-full counters
    alone because seeded/legacy data may include baseline workload not represented
    in assignment history.
    """
    if rep.current_active_leads < rep.max_active_leads:
        return
    active_count = (
        db.query(Assignment)
        .filter(
            Assignment.representative_id == rep.id,
            Assignment.is_active.is_(True),
        )
        .count()
    )
    if active_count < rep.current_active_leads:
        rep.current_active_leads = active_count


@dataclass(frozen=True)
class _ScoredRepresentative:
    representative: Representative
    score: int
    breakdown: AssignmentScoreBreakdown
    reasons: list[str]


def _normalize(value: object | None) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().lower().split())


def _json_values(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    if isinstance(value, dict):
        return [str(item) for item in value.values() if item is not None]
    return []


def _has_match(needles: list[str], haystacks: list[str]) -> bool:
    normalized_needles = [item for item in map(_normalize, needles) if item]
    normalized_haystacks = [item for item in map(_normalize, haystacks) if item]
    return any(
        needle == value
        or (len(needle) >= 4 and needle in value)
        or (len(value) >= 4 and value in needle)
        for needle in normalized_needles
        for value in normalized_haystacks
    )


def _lead_or_404(db: Session, lead_id: uuid.UUID) -> Lead:
    lead = (
        db.query(Lead)
        .options(
            joinedload(Lead.organization),
            selectinload(Lead.products),
        )
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)
    return lead


def _relationship_representative_ids(db: Session, lead: Lead) -> set[uuid.UUID]:
    if lead.organization_id is None:
        return set()

    assignment_ids = (
        db.query(Assignment.representative_id)
        .join(Lead, Assignment.lead_id == Lead.id)
        .filter(Lead.organization_id == lead.organization_id)
        .distinct()
        .all()
    )
    interaction_ids = (
        db.query(LeadInteraction.representative_id)
        .join(Lead, LeadInteraction.lead_id == Lead.id)
        .filter(
            Lead.organization_id == lead.organization_id,
            LeadInteraction.representative_id.isnot(None),
        )
        .distinct()
        .all()
    )
    previously_assigned_ids = (
        db.query(Lead.assigned_representative_id)
        .filter(
            Lead.organization_id == lead.organization_id,
            Lead.assigned_representative_id.isnot(None),
        )
        .distinct()
        .all()
    )
    return {
        row[0]
        for row in [*assignment_ids, *interaction_ids, *previously_assigned_ids]
        if row[0] is not None
    }


def _territory_matches(lead: Lead, rep: Representative) -> bool:
    territory = rep.territory
    if territory is None:
        return False

    lead_country = _normalize(lead.country)
    territory_countries = {
        _normalize(country) for country in _json_values(territory.countries)
    }
    if lead_country and lead_country in territory_countries:
        return True

    lead_locations = {
        _normalize(location)
        for location in (lead.city, lead.state, lead.country)
        if location
    }
    territory_locations = {
        _normalize(location) for location in (territory.name, territory.region) if location
    }
    return bool(lead_locations & territory_locations)


def _score_representative(
    lead: Lead,
    rep: Representative,
    relationship_ids: set[uuid.UUID],
) -> _ScoredRepresentative:
    reasons: list[str] = []
    territory_points = 0.0
    if _territory_matches(lead, rep):
        territory_points = _SCORE_WEIGHTS["territory"]
        if rep.territory is not None:
            reasons.append(f"{rep.territory.name} territory match")

    lead_therapeutic_areas = [
        area
        for area in [
            lead.therapeutic_area,
            *(product.therapeutic_area for product in lead.products),
        ]
        if area
    ]
    rep_therapeutic_areas = _json_values(rep.therapeutic_areas)
    therapeutic_match = _has_match(lead_therapeutic_areas, rep_therapeutic_areas)
    therapeutic_points = (
        _SCORE_WEIGHTS["therapeutic_specialization"] * 0.6
        if therapeutic_match
        else 0.0
    )

    product_attributes = [
        attribute
        for product in lead.products
        for attribute in (product.name, product.category, product.therapeutic_area)
        if attribute
    ]
    product_match = _has_match(product_attributes, _json_values(rep.specializations))
    product_points = (
        _SCORE_WEIGHTS["therapeutic_specialization"] * 0.4
        if product_match
        else 0.0
    )
    if therapeutic_match and lead_therapeutic_areas:
        reasons.append(f"{lead_therapeutic_areas[0].title()} specialist")
    if product_match:
        matched_product = next(
            (
                product.name
                for product in lead.products
                if _has_match(
                    [product.name, product.category, product.therapeutic_area],
                    _json_values(rep.specializations),
                )
            ),
            "product",
        )
        reasons.append(f"{matched_product} product expertise")

    lead_segments: list[str] = []
    if lead.organization is not None:
        lead_segments.append(lead.organization.type.value)
        if lead.organization.industry_segment:
            lead_segments.append(lead.organization.industry_segment)
    segment_match = _has_match(lead_segments, _json_values(rep.customer_segments))
    segment_points = (
        _SCORE_WEIGHTS["customer_segment"] if segment_match else 0.0
    )
    if segment_match and lead_segments:
        reasons.append(f"{lead_segments[0].replace('_', ' ').title()} segment expertise")

    availability_points = (
        _SCORE_WEIGHTS["availability"] if rep.is_available else 0.0
    )
    if rep.is_available:
        reasons.append("Available for new leads")

    capacity = max(rep.max_active_leads, 1)
    utilization = min(max(rep.current_active_leads / capacity, 0.0), 1.0)
    workload_points = _SCORE_WEIGHTS["workload"] * (1.0 - utilization)
    if utilization <= 0.25:
        reasons.append("Low current workload")
    elif utilization >= 0.8:
        reasons.append("Current workload near capacity")

    relationship_points = 0.0
    if rep.id in relationship_ids:
        relationship_points = _SCORE_WEIGHTS["relationship"]
        reasons.append("Previous customer relationship")

    conversion_rate = rep.avg_conversion_rate
    if conversion_rate > 1:
        conversion_rate /= 100.0
    conversion_rate = min(max(conversion_rate, 0.0), 1.0)
    performance_weight = _SCORE_WEIGHTS["historical_performance"]
    closed_deals_progress = min(max(rep.total_deals_closed, 0) / 50.0, 1.0)
    performance_points = (
        performance_weight * 0.8 * conversion_rate
        + performance_weight * 0.2 * closed_deals_progress
    )
    if conversion_rate > 0 or rep.total_deals_closed > 0:
        reasons.append(
            f"Historical performance: {conversion_rate:.0%} conversion rate, "
            f"{rep.total_deals_closed} deals closed"
        )

    breakdown = AssignmentScoreBreakdown(
        territory=territory_points,
        therapeutic_specialization=therapeutic_points + product_points,
        customer_segment=segment_points,
        availability=availability_points,
        workload=workload_points,
        relationship=relationship_points,
        historical_performance=performance_points,
    )
    score = min(100, max(0, round(sum(breakdown.model_dump().values()))))
    return _ScoredRepresentative(rep, score, breakdown, reasons)


def _load_representatives(db: Session) -> list[Representative]:
    representatives = (
        db.query(Representative)
        .join(Representative.user)
        .options(
            joinedload(Representative.user),
            joinedload(Representative.territory),
        )
        .all()
    )
    for rep in representatives:
        _refresh_stale_capacity_counter(db, rep)
    return representatives


def _availability_reason(rep: Representative, today: date) -> str | None:
    """Return the first data-backed reason a representative is not eligible."""
    if not rep.user.is_active:
        return "INACTIVE_USER"
    if rep.availability_status == RepresentativeAvailabilityStatus.ON_LEAVE:
        return "ON_LEAVE"
    if rep.availability_status != RepresentativeAvailabilityStatus.AVAILABLE:
        return rep.availability_status.value
    if not rep.is_available:
        return "UNAVAILABLE"
    if rep.leave_start_date is not None and today >= rep.leave_start_date:
        if rep.leave_end_date is None or today <= rep.leave_end_date:
            return "ON_LEAVE"
    if rep.current_active_leads >= rep.max_active_leads:
        return "AT_CAPACITY"
    if rep.territory is not None and not rep.territory.is_active:
        return "INACTIVE_TERRITORY"
    return None


def _eligible_representatives(
    representatives: list[Representative],
    *,
    today: date | None = None,
) -> tuple[list[Representative], list[ExcludedRepresentative]]:
    today = today or date.today()
    eligible: list[Representative] = []
    excluded: list[ExcludedRepresentative] = []
    for rep in representatives:
        reason = _availability_reason(rep, today)
        if reason is None:
            eligible.append(rep)
        else:
            excluded.append(
                ExcludedRepresentative(
                    representative_id=rep.id,
                    name=rep.user.full_name,
                    reason=reason,
                )
            )
    return eligible, excluded


def _candidate(scored: _ScoredRepresentative) -> AssignmentCandidate:
    rep = scored.representative
    return AssignmentCandidate(
        representative_id=rep.id,
        representative_name=rep.user.full_name,
        territory_name=rep.territory.name if rep.territory is not None else None,
        match_score=scored.score,
        score_breakdown=scored.breakdown,
        reasons=scored.reasons,
    )


def recommend_representatives(
    db: Session,
    lead_id: uuid.UUID,
    *,
    top_n: int = 5,
) -> AssignmentRecommendationResponse:
    """Rank available, active, under-capacity representatives for a lead."""
    lead = _lead_or_404(db, lead_id)
    relationship_ids = _relationship_representative_ids(db, lead)
    representatives = _load_representatives(db)
    eligible, excluded = _eligible_representatives(representatives)
    scored: list[_ScoredRepresentative] = []

    for rep in eligible:
        scored.append(_score_representative(lead, rep, relationship_ids))

    scored.sort(
        key=lambda result: (
            -result.score,
            -(result.representative.max_active_leads - result.representative.current_active_leads),
            result.representative.id.int,
        )
    )
    return AssignmentRecommendationResponse(
        lead_id=lead.id,
        recommendations=[_candidate(result) for result in scored[:top_n]],
        excluded_representatives=excluded,
    )


def _representative_or_404(
    db: Session, representative_id: uuid.UUID
) -> Representative:
    rep = (
        db.query(Representative)
        .options(
            joinedload(Representative.user),
            joinedload(Representative.territory),
        )
        .filter(Representative.id == representative_id)
        .with_for_update(of=Representative)
        .first()
    )
    if rep is None:
        raise NotFoundError("Representative", representative_id)
    _refresh_stale_capacity_counter(db, rep)
    return rep


def assign_representative(
    db: Session,
    lead_id: uuid.UUID,
    payload: AssignmentRequest,
    *,
    assigned_by: User | None,
    can_override_unavailable: bool,
) -> AssignmentResult | UnassignedAssignmentResult:
    """Assign a selected representative or the highest-ranked suitable rep."""
    if payload.override_unavailable and not can_override_unavailable:
        raise ConflictError("Only a manager or admin may override availability.")
    if payload.override_unavailable and payload.representative_id is None:
        raise ConflictError(
            "An unavailable-representative override requires representative_id."
        )

    lead = (
        db.query(Lead)
        .options(joinedload(Lead.assigned_representative))
        .filter(Lead.id == lead_id)
        .with_for_update(of=Lead)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    if payload.representative_id is None:
        recommendations = recommend_representatives(db, lead_id, top_n=1)
        if not recommendations.recommendations:
            db.rollback()
            return UnassignedAssignmentResult(
                lead_id=lead.id,
                reason="No suitable available representative has capacity.",
            )
        representative_id = recommendations.recommendations[0].representative_id
        method = AssignmentMethod.AI_RECOMMENDED
    else:
        representative_id = payload.representative_id
        method = AssignmentMethod.MANUAL

    rep = _representative_or_404(db, representative_id)
    if not rep.user.is_active:
        raise ConflictError("Cannot assign a lead to an inactive user.")
    if rep.territory is not None and not rep.territory.is_active:
        raise ConflictError("Cannot assign a lead to a representative in an inactive territory.")
    unavailable_reason = _availability_reason(rep, date.today())
    # Leave is never overrideable: historical assignments remain intact, but
    # no new work may be routed to someone whose leave data is active.
    if unavailable_reason == "ON_LEAVE":
        raise ConflictError("Cannot assign a lead to a representative who is on leave.")
    if unavailable_reason is not None and not payload.override_unavailable:
        raise ConflictError(
            "Cannot assign an unavailable representative without a manager override."
        )
    if rep.current_active_leads >= rep.max_active_leads:
        raise ConflictError("Cannot assign a lead to a representative at capacity.")
    if lead.assigned_representative_id == rep.id:
        raise ConflictError("Lead is already assigned to this representative.")

    relationship_ids = _relationship_representative_ids(db, lead)
    scored = _score_representative(lead, rep, relationship_ids)

    old_representative_id = lead.assigned_representative_id
    if old_representative_id is not None:
        previous_assignments = (
            db.query(Assignment)
            .filter(
                Assignment.lead_id == lead.id,
                Assignment.is_active.is_(True),
            )
            .with_for_update()
            .all()
        )
        now = datetime.now(timezone.utc)
        for previous in previous_assignments:
            previous.is_active = False
            previous.unassigned_at = now

        old_rep = (
            db.query(Representative)
            .filter(Representative.id == old_representative_id)
            .with_for_update(of=Representative)
            .first()
        )
        if old_rep is not None:
            _refresh_stale_capacity_counter(db, old_rep)
            if old_rep.current_active_leads > 0:
                old_rep.current_active_leads -= 1

    lead.assigned_representative_id = rep.id
    if lead.status in {
        LeadStatus.NEW,
        LeadStatus.ENRICHED,
        LeadStatus.QUALIFIED,
        LeadStatus.SCORED,
    }:
        lead.status = LeadStatus.ASSIGNED
    rep.current_active_leads += 1

    reasons = list(scored.reasons)
    if payload.override_unavailable:
        reasons.append("Manager override: representative unavailable")
    reason = f"Match score {scored.score}/100. " + (
        "; ".join(reasons) if reasons else "No additional matching signals."
    )
    assignment = Assignment(
        lead_id=lead.id,
        representative_id=rep.id,
        assigned_by_id=assigned_by.id if assigned_by is not None else None,
        method=method,
        reason=reason,
        ai_confidence_score=None,
        is_active=True,
    )
    db.add(assignment)
    db.flush()

    record_audit_log(
        db,
        action="assignment.created",
        entity_type="lead",
        entity_id=lead.id,
        old_values={"assigned_representative_id": str(old_representative_id) if old_representative_id else None},
        new_values={
            "assignment_id": str(assignment.id),
            "representative_id": str(rep.id),
            "match_score": scored.score,
            "score_breakdown": scored.breakdown.model_dump(),
            "reasons": reasons,
            "override_unavailable": payload.override_unavailable,
            "method": method.value,
        },
        user_id=assigned_by.id if assigned_by is not None else None,
    )
    db.commit()
    db.refresh(assignment)

    return AssignmentResult(
        assignment_id=assignment.id,
        lead_id=lead.id,
        representative_id=rep.id,
        representative_name=rep.user.full_name,
        match_score=scored.score,
        score_breakdown=scored.breakdown,
        reasons=reasons,
        method=method,
        assigned_at=assignment.created_at,
        overrode_unavailability=payload.override_unavailable,
    )


def auto_assign_high_priority_leads(
    db: Session,
    *,
    assigned_by: User | None,
) -> BulkAssignmentResult:
    """Assign every unassigned high-priority lead using the live workload state."""
    leads = (
        db.query(Lead)
        .filter(
            Lead.priority.in_([LeadPriority.HIGH, LeadPriority.CRITICAL]),
            Lead.assigned_representative_id.is_(None),
        )
        .order_by(Lead.priority.desc(), Lead.created_at.asc(), Lead.id.asc())
        .all()
    )
    results: list[AssignmentResult | UnassignedAssignmentResult] = []
    for lead in leads:
        result = assign_representative(
            db,
            lead.id,
            AssignmentRequest(),
            assigned_by=assigned_by,
            can_override_unavailable=False,
        )
        results.append(result)
    unassigned = len(leads) - sum(
        1 for result in results if isinstance(result, AssignmentResult)
    )
    return BulkAssignmentResult(
        assigned=len(leads) - unassigned,
        unassigned=unassigned,
        results=results,
    )


def get_representative_workload(
    db: Session, representative_id: uuid.UUID
) -> RepresentativeWorkload:
    rep = (
        db.query(Representative)
        .options(joinedload(Representative.user))
        .filter(Representative.id == representative_id)
        .first()
    )
    if rep is None:
        raise NotFoundError("Representative", representative_id)
    _refresh_stale_capacity_counter(db, rep)

    capacity = max(rep.max_active_leads, 1)
    utilization = min(rep.current_active_leads / capacity, 1.0)
    return RepresentativeWorkload(
        representative_id=rep.id,
        representative_name=rep.user.full_name,
        active_leads=rep.current_active_leads,
        max_active_leads=rep.max_active_leads,
        remaining_capacity=max(rep.max_active_leads - rep.current_active_leads, 0),
        utilization_percent=round(utilization * 100, 2),
        is_available=rep.is_available,
        availability_status=rep.availability_status,
        leave_start_date=rep.leave_start_date,
        leave_end_date=rep.leave_end_date,
        at_capacity=rep.current_active_leads >= rep.max_active_leads,
    )
