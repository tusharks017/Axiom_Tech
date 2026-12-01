"""REST API routes for Analytics."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_optional_current_user
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
    summary="Get aggregated pipeline and lead analytics overview",
)
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> AnalyticsOverviewResponse:
    if current_user is not None and current_user.role == UserRole.REPRESENTATIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Analytics overview is restricted to managers and administrators.",
        )
    return analytics_service.get_overview(db)
