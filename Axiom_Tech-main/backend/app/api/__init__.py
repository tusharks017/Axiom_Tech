"""Central API router aggregating all v1 endpoints."""

from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.interactions import router as interactions_router
from app.api.leads import router as leads_router
from app.api.opportunities import router as opportunities_router
from app.api.organizations import router as organizations_router
from app.api.representatives import router as representatives_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(ai_router)
api_router.include_router(health_router)
api_router.include_router(leads_router)
api_router.include_router(interactions_router)
api_router.include_router(organizations_router)
api_router.include_router(representatives_router)
api_router.include_router(opportunities_router)
api_router.include_router(analytics_router)
