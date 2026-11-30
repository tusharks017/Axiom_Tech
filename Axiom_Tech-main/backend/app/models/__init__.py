"""Re-export every ORM model so that ``from app.models import *`` or a
simple ``import app.models`` registers them all with the metadata.

Alembic and ``Base.metadata.create_all`` rely on this.
"""

from app.models.user import User  # noqa: F401
from app.models.territory import Territory  # noqa: F401
from app.models.representative import Representative  # noqa: F401
from app.models.organization import Organization  # noqa: F401
from app.models.product import Product  # noqa: F401
from app.models.lead import Lead, lead_products  # noqa: F401
from app.models.lead_interaction import LeadInteraction  # noqa: F401
from app.models.opportunity import Opportunity  # noqa: F401
from app.models.assignment import Assignment  # noqa: F401
from app.models.audit_log import AuditLog  # noqa: F401

__all__ = [
    "User",
    "Territory",
    "Representative",
    "Organization",
    "Product",
    "Lead",
    "lead_products",
    "LeadInteraction",
    "Opportunity",
    "Assignment",
    "AuditLog",
]
