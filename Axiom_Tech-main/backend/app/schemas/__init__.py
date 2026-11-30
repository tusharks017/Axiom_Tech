"""Re-export all Pydantic schemas for convenient imports."""

from app.schemas.analytics import (  # noqa: F401
    AnalyticsOverviewResponse,
    CountByKey,
    StageMetrics,
)
from app.schemas.assignment import (  # noqa: F401
    AssignmentCandidate,
    AssignmentCreate,
    AssignmentRead,
    AssignmentRecommendationResponse,
    AssignmentRequest,
    AssignmentResult,
    AssignmentScoreBreakdown,
    RepresentativeWorkload,
)
from app.schemas.auth import (  # noqa: F401
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.audit_log import AuditLogCreate, AuditLogRead  # noqa: F401
from app.schemas.common import (  # noqa: F401
    ErrorDetail,
    ErrorResponse,
    MessageResponse,
    PaginatedResponse,
    PaginationParams,
    SortOrder,
)
from app.schemas.lead import (  # noqa: F401
    AssignedRepresentativeSummary,
    LeadBrief,
    LeadCreate,
    LeadDetail,
    LeadRead,
    LeadSortBy,
    LeadUpdate,
)
from app.schemas.lead_interaction import (  # noqa: F401
    InteractionSortBy,
    LeadInteractionCreate,
    LeadInteractionRead,
)
from app.schemas.opportunity import (  # noqa: F401
    OpportunityCreate,
    OpportunityDetail,
    OpportunityRead,
    OpportunitySortBy,
    OpportunityUpdate,
)
from app.schemas.organization import (  # noqa: F401
    OrganizationCreate,
    OrganizationRead,
    OrganizationSortBy,
    OrganizationUpdate,
)
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate  # noqa: F401
from app.schemas.representative import (  # noqa: F401
    RepresentativeCreate,
    RepresentativeDetail,
    RepresentativeRead,
    RepresentativeSortBy,
    RepresentativeUpdate,
)
from app.schemas.territory import (  # noqa: F401
    TerritoryCreate,
    TerritoryRead,
    TerritoryUpdate,
)
from app.schemas.user import UserCreate, UserRead, UserUpdate  # noqa: F401
