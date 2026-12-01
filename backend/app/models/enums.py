"""Domain enumerations used across models and schemas.

Each Python ``enum.Enum`` maps to a native PostgreSQL ENUM type via
SQLAlchemy.  Alembic can extend them later with
``ALTER TYPE … ADD VALUE``.
"""

import enum


# ── User / Auth ──────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    REPRESENTATIVE = "representative"


# ── Organization ─────────────────────────────────────────────────────────────

class OrganizationType(str, enum.Enum):
    PHARMA_MANUFACTURER = "pharma_manufacturer"
    BIOTECH = "biotech"
    CRO = "cro"
    CMO = "cmo"
    HOSPITAL = "hospital"
    CLINIC = "clinic"
    RESEARCH_INSTITUTE = "research_institute"
    DISTRIBUTOR = "distributor"
    GOVERNMENT = "government"
    ACADEMIC = "academic"
    OTHER = "other"


# ── Lead ─────────────────────────────────────────────────────────────────────

class LeadSource(str, enum.Enum):
    WEBSITE = "website"
    CONFERENCE = "conference"
    REFERRAL = "referral"
    COLD_OUTREACH = "cold_outreach"
    INBOUND_CALL = "inbound_call"
    WEBINAR = "webinar"
    TRADESHOW = "tradeshow"
    PARTNER = "partner"
    PUBLICATION = "publication"
    OTHER = "other"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    ENRICHED = "enriched"
    QUALIFIED = "qualified"
    SCORED = "scored"
    ASSIGNED = "assigned"
    CONTACTED = "contacted"
    ENGAGED = "engaged"
    NEGOTIATION = "negotiation"
    CONVERTED = "converted"
    DISQUALIFIED = "disqualified"
    LOST = "lost"


class LeadPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PurchaseIntent(str, enum.Enum):
    EXPLORING = "exploring"
    EVALUATING = "evaluating"
    READY_TO_BUY = "ready_to_buy"
    RENEWING = "renewing"


class PurchaseTimeline(str, enum.Enum):
    IMMEDIATE = "immediate"           # < 1 month
    SHORT_TERM = "short_term"         # 1–3 months
    MID_TERM = "mid_term"             # 3–6 months
    LONG_TERM = "long_term"           # 6–12 months
    EXPLORATORY = "exploratory"       # > 12 months / no timeline


# ── Interaction ──────────────────────────────────────────────────────────────

class InteractionType(str, enum.Enum):
    EMAIL = "email"
    CALL = "call"
    MEETING = "meeting"
    DEMO = "demo"
    WEBINAR = "webinar"
    CONFERENCE = "conference"
    NOTE = "note"
    SYSTEM = "system"


class InteractionDirection(str, enum.Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    SYSTEM = "system"


# ── Opportunity ──────────────────────────────────────────────────────────────

class OpportunityStage(str, enum.Enum):
    QUALIFICATION = "qualification"
    NEEDS_ANALYSIS = "needs_analysis"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


# ── Assignment ───────────────────────────────────────────────────────────────

class AssignmentMethod(str, enum.Enum):
    MANUAL = "manual"
    AI_RECOMMENDED = "ai_recommended"
    ROUND_ROBIN = "round_robin"
    LOAD_BALANCED = "load_balanced"
    TERRITORY_MATCH = "territory_match"


class RepresentativeAvailabilityStatus(str, enum.Enum):
    """Operational availability used by the assignment engine."""

    AVAILABLE = "AVAILABLE"
    ON_LEAVE = "ON_LEAVE"
    UNAVAILABLE = "UNAVAILABLE"
