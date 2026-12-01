"""REST API routes for Leads."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_optional_current_user, require_roles
from app.models.assignment import Assignment
from app.models.enums import LeadPriority, LeadSource, LeadStatus, UserRole
from app.models.representative import Representative
from app.models.user import User
from app.schemas.assignment import (
    AssignmentRead,
    AssignmentRecommendationResponse,
    AssignmentRequest,
    AssignmentResult,
    BulkAssignmentResult,
    UnassignedAssignmentResult,
)
from app.schemas.common import ErrorResponse, MessageResponse, PaginatedResponse, SortOrder
from app.schemas.lead import LeadBrief, LeadCreate, LeadDetail, LeadSortBy, LeadUpdate
from app.schemas.lead_intelligence import (
    ConversionPredictionResponse,
    DuplicateCheckResult,
    LeadEnrichment,
    LeadPipelineResponse,
    LeadScoreResponse,
)
from app.services import (
    assignment as assignment_service,
    lead_conversion_service,
    lead_intelligence_service,
    lead_pipeline_service,
    lead_scoring_service,
    lead_service,
)

router = APIRouter(prefix="/leads", tags=["leads"])


def _get_rep_id_for_user(db: Session, user: User) -> uuid.UUID | None:
    rep = db.query(Representative).filter(Representative.user_id == user.id).first()
    return rep.id if rep else None


def _enforce_lead_access(db: Session, lead_id: uuid.UUID, current_user: User | None) -> LeadDetail:
    lead = lead_service.get_lead(db, lead_id)
    if current_user is not None and current_user.role == UserRole.REPRESENTATIVE:
        rep_id = _get_rep_id_for_user(db, current_user)
        if rep_id is None or lead.assigned_representative_id != rep_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Representatives may only access leads assigned to them.",
            )
    return lead


@router.post(
    "",
    response_model=LeadDetail,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Capture a new lead (optionally running the full AI pipeline)",
)
def create_lead(
    payload: LeadCreate,
    run_pipeline: bool = Query(default=False, description="Execute full AI pipeline immediately"),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> LeadDetail:
    creator_rep_id = None
    if current_user is not None and current_user.role == UserRole.REPRESENTATIVE:
        creator_rep_id = _get_rep_id_for_user(db, current_user)
        if creator_rep_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your account does not have a representative profile yet.",
            )

    created = lead_service.create_lead(
        db,
        payload,
        assigned_representative_id=creator_rep_id,
        assigned_by_id=current_user.id if current_user is not None else None,
    )
    if run_pipeline:
        result = lead_pipeline_service.run_lead_pipeline(
            db, created.id, current_user=current_user
        )
        return result.lead
    return created


@router.post(
    "/{lead_id}/pipeline",
    response_model=LeadPipelineResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Run the full AI enrichment, duplicate check, scoring, conversion, rep match, and next-action pipeline",
)
def run_lead_pipeline(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> LeadPipelineResponse:
    _enforce_lead_access(db, lead_id, current_user)
    return lead_pipeline_service.run_lead_pipeline(db, lead_id, current_user=current_user)


@router.get(
    "",
    response_model=PaginatedResponse[LeadBrief],
    summary="List leads with pagination, filtering, and sorting",
)
def list_leads(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=25, ge=1, le=100, description="Items per page"),
    lead_status: LeadStatus | None = Query(default=None, alias="status"),
    priority: LeadPriority | None = Query(default=None),
    source: LeadSource | None = Query(default=None),
    therapeutic_area: str | None = Query(default=None, min_length=1, max_length=255),
    country: str | None = Query(default=None, min_length=1, max_length=100),
    organization_id: uuid.UUID | None = Query(default=None),
    assigned_representative_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    sort_by: LeadSortBy = Query(default=LeadSortBy.CREATED_AT),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> PaginatedResponse[LeadBrief]:
    effective_rep_id = assigned_representative_id
    if current_user is not None and current_user.role == UserRole.REPRESENTATIVE:
        rep_id = _get_rep_id_for_user(db, current_user)
        if rep_id is None:
            return PaginatedResponse[LeadBrief](
                items=[], total=0, page=page, page_size=page_size, total_pages=0
            )
        effective_rep_id = rep_id

    return lead_service.list_leads(
        db,
        page=page,
        page_size=page_size,
        status=lead_status,
        priority=priority,
        source=source,
        therapeutic_area=therapeutic_area,
        country=country,
        organization_id=organization_id,
        assigned_representative_id=effective_rep_id,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/{lead_id}/assignment-recommendation",
    response_model=AssignmentRecommendationResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Preview the best available representative without assigning",
)
def preview_assignment(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> AssignmentRecommendationResponse:
    return assignment_service.recommend_representatives(db, lead_id, top_n=5)


@router.get(
    "/{lead_id}",
    response_model=LeadDetail,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Get full details of a lead",
)
def get_lead(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> LeadDetail:
    return _enforce_lead_access(db, lead_id, current_user)


@router.post(
    "/{lead_id}/enrich",
    response_model=LeadEnrichment,
    responses={404: {"model": ErrorResponse}},
    summary="Derive structured enrichment data for a lead",
)
def enrich_lead(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> LeadEnrichment:
    return lead_intelligence_service.enrich_lead(db, lead_id)


@router.post(
    "/{lead_id}/duplicate-check",
    response_model=DuplicateCheckResult,
    responses={404: {"model": ErrorResponse}},
    summary="Check whether a lead matches an existing lead",
)
def check_lead_duplicate(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DuplicateCheckResult:
    return lead_intelligence_service.check_duplicate(db, lead_id)


@router.post(
    "/{lead_id}/score",
    response_model=LeadScoreResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Score and qualify a lead with SHAP explainability",
)
def score_lead(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> LeadScoreResponse:
    return lead_scoring_service.score_lead(db, lead_id)


@router.post(
    "/{lead_id}/predict-conversion",
    response_model=ConversionPredictionResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Predict calibrated lead conversion probability with SHAP explainability",
)
def predict_lead_conversion(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ConversionPredictionResponse:
    return lead_conversion_service.predict_lead_conversion(db, lead_id)


@router.post(
    "/{lead_id}/recommend-representative",
    response_model=AssignmentRecommendationResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Rank suitable representatives with explainable match scores",
)
def recommend_representative(
    lead_id: uuid.UUID,
    top_n: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
) -> AssignmentRecommendationResponse:
    return assignment_service.recommend_representatives(db, lead_id, top_n=top_n)


@router.post(
    "/{lead_id}/assign",
    response_model=AssignmentResult | UnassignedAssignmentResult,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
    summary="Assign a lead to a representative and store assignment history",
)
def assign_lead(
    lead_id: uuid.UUID,
    payload: AssignmentRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> AssignmentResult | UnassignedAssignmentResult:
    is_manager = current_user is not None and current_user.role in {
        UserRole.MANAGER,
        UserRole.ADMIN,
    }
    if payload.override_unavailable and not is_manager:
        if current_user is None:
            raise HTTPException(
                status_code=401,
                detail="A manager or admin bearer token is required for this override.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        raise HTTPException(
            status_code=403,
            detail="Only a manager or admin may override representative availability.",
        )
    return assignment_service.assign_representative(
        db,
        lead_id,
        payload,
        assigned_by=current_user,
        can_override_unavailable=is_manager,
    )


@router.post(
    "/auto-assign",
    response_model=BulkAssignmentResult,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Automatically assign unassigned high-priority leads",
)
def auto_assign_high_priority_leads(
    db: Session = Depends(get_db),
    manager: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> BulkAssignmentResult:
    return assignment_service.auto_assign_high_priority_leads(
        db,
        assigned_by=manager,
    )


@router.get(
    "/{lead_id}/assignments",
    response_model=list[AssignmentRead],
    responses={404: {"model": ErrorResponse}},
    summary="List assignment history for a lead",
)
def list_lead_assignments(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> list[AssignmentRead]:
    lead_service.get_lead(db, lead_id)
    rows = (
        db.query(Assignment)
        .filter(Assignment.lead_id == lead_id)
        .order_by(Assignment.created_at.desc())
        .all()
    )
    return [AssignmentRead.model_validate(r) for r in rows]


@router.put(
    "/{lead_id}",
    response_model=LeadDetail,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Update a lead",
)
def update_lead(
    lead_id: uuid.UUID,
    payload: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> LeadDetail:
    _enforce_lead_access(db, lead_id, current_user)
    return lead_service.update_lead(db, lead_id, payload)


@router.delete(
    "/{lead_id}",
    response_model=MessageResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete a lead",
)
def delete_lead(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> MessageResponse:
    if current_user is not None and current_user.role == UserRole.REPRESENTATIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only managers or admins may delete leads.",
        )
    return lead_service.delete_lead(db, lead_id)
