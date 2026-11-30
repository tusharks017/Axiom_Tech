"""NLP-based lead enrichment and hybrid duplicate detection."""

from __future__ import annotations

import re
import uuid
from difflib import SequenceMatcher
from functools import lru_cache

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.models.enums import OrganizationType, PurchaseIntent
from app.models.lead import Lead
from app.models.lead_interaction import LeadInteraction
from app.models.product import Product
from app.schemas.lead_intelligence import (
    BusinessPotential,
    DuplicateCheckResult,
    LeadEnrichment,
)

_DUPLICATE_THRESHOLD = 0.78
_THERAPEUTIC_AREAS = {
    "oncology": ("oncology", "cancer", "tumor", "tumour"),
    "immunology": ("immunology", "immune", "autoimmune"),
    "cardiology": ("cardiology", "cardiac", "cardiovascular"),
    "neurology": ("neurology", "neurological", "neurodegenerative"),
    "dermatology": ("dermatology", "dermatological", "skin"),
    "infectious disease": ("infectious disease", "antiviral", "antibiotic"),
    "rare disease": ("rare disease", "orphan disease"),
    "ophthalmology": ("ophthalmology", "ocular"),
    "endocrinology": ("endocrinology", "diabetes", "metabolic"),
    "gastroenterology": ("gastroenterology", "gastrointestinal"),
}
_ORGANIZATION_TYPES = {
    OrganizationType.PHARMA_MANUFACTURER: ("pharmaceutical", "pharma manufacturer", "drug manufacturer"),
    OrganizationType.BIOTECH: ("biotech", "biotechnology"),
    OrganizationType.CRO: ("cro", "contract research"),
    OrganizationType.CMO: ("cmo", "contract manufacturing"),
    OrganizationType.HOSPITAL: ("hospital", "medical center", "medical centre"),
    OrganizationType.CLINIC: ("clinic", "clinical practice"),
    OrganizationType.RESEARCH_INSTITUTE: ("research institute", "research center", "research centre"),
    OrganizationType.DISTRIBUTOR: ("distributor", "distribution"),
    OrganizationType.GOVERNMENT: ("government", "public health agency"),
    OrganizationType.ACADEMIC: ("university", "academic", "college"),
}
_INTENT_PHRASES = {
    PurchaseIntent.READY_TO_BUY: ("ready to purchase", "ready to buy", "place an order", "purchase order"),
    PurchaseIntent.EVALUATING: ("evaluating", "assessment", "compare vendors", "request for proposal", "rfp"),
    PurchaseIntent.RENEWING: ("renewal", "renewing", "extend our contract"),
    PurchaseIntent.EXPLORING: ("exploring", "researching", "learn more", "early stage"),
}
_DEPARTMENT_TERMS = {
    "Research & Development": ("research and development", "r&d", "research"),
    "Procurement": ("procurement", "purchasing", "sourcing"),
    "Clinical Operations": ("clinical operations", "clinical trial", "clinical"),
    "Commercial": ("commercial", "sales", "marketing"),
    "Manufacturing": ("manufacturing", "production"),
    "Regulatory Affairs": ("regulatory affairs", "regulatory"),
    "Medical Affairs": ("medical affairs", "medical science"),
}
@lru_cache(maxsize=1)
def _spacy_pipeline():
    if not settings.NLP_SPACY_MODEL:
        return None
    import spacy

    return spacy.load(settings.NLP_SPACY_MODEL)


@lru_cache(maxsize=1)
def _sentence_transformer():
    if not settings.NLP_SENTENCE_TRANSFORMER_MODEL:
        return None
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.NLP_SENTENCE_TRANSFORMER_MODEL)


def _normalize_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", (value or "").casefold()).strip()


def _normalize_email(value: str | None) -> str:
    return _normalize_text(value)


def _normalize_phone(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def _similarity(left: str | None, right: str | None) -> float:
    left_normalized = _normalize_text(left)
    right_normalized = _normalize_text(right)
    if not left_normalized or not right_normalized:
        return 0.0
    return SequenceMatcher(None, left_normalized, right_normalized).ratio()


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)


def _extract_entities(text: str) -> tuple[str | None, str | None]:
    nlp = _spacy_pipeline()
    if nlp is None or not text.strip():
        return None, None
    doc = nlp(text)
    organization = next((entity.text for entity in doc.ents if entity.label_ == "ORG"), None)
    location = next(
        (entity.text for entity in doc.ents if entity.label_ in {"GPE", "LOC"}), None
    )
    return organization, location


def _lead_context(db: Session, lead: Lead) -> tuple[str, list[str]]:
    interactions = (
        db.query(LeadInteraction)
        .filter(LeadInteraction.lead_id == lead.id)
        .order_by(LeadInteraction.occurred_at.desc())
        .all()
    )
    parts = [
        lead.notes or "",
        lead.job_title or "",
        lead.department or "",
        lead.therapeutic_area or "",
    ]
    for interaction in interactions:
        parts.extend(
            value or ""
            for value in (interaction.subject, interaction.content, interaction.outcome)
        )
    return "\n".join(parts), [
        value
        for interaction in interactions
        for value in (interaction.subject, interaction.content, interaction.outcome)
        if value
    ]


def _intent_from_text(text: str) -> PurchaseIntent | None:
    for intent, phrases in _INTENT_PHRASES.items():
        if _contains_any(text, phrases):
            return intent
    return None


def _business_potential(lead: Lead, intent: PurchaseIntent | None, indicators: list[str]) -> BusinessPotential:
    strong_intent = intent in {PurchaseIntent.READY_TO_BUY, PurchaseIntent.EVALUATING}
    if strong_intent and (lead.estimated_value or 0) >= 100_000:
        return BusinessPotential.HIGH
    if strong_intent or (lead.engagement_score or 0) >= 60 or len(indicators) >= 2:
        return BusinessPotential.MEDIUM
    return BusinessPotential.LOW


def enrich_lead(db: Session, lead_id: uuid.UUID) -> LeadEnrichment:
    """Derive structured intelligence from a lead without mutating CRM data."""
    lead = (
        db.query(Lead)
        .options(joinedload(Lead.organization), selectinload(Lead.products))
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    context, interaction_texts = _lead_context(db, lead)
    context_lower = context.casefold()
    entity_organization, entity_location = _extract_entities(context)
    area = lead.therapeutic_area
    if not area:
        area = next(
            (
                label
                for label, terms in _THERAPEUTIC_AREAS.items()
                if _contains_any(context_lower, terms)
            ),
            None,
        )

    organization_type = lead.organization.type if lead.organization else None
    if organization_type in (None, OrganizationType.OTHER):
        organization_type = next(
            (
                org_type
                for org_type, terms in _ORGANIZATION_TYPES.items()
                if _contains_any(context_lower, terms)
            ),
            organization_type,
        )

    department = lead.department
    if not department:
        department = next(
            (
                label
                for label, terms in _DEPARTMENT_TERMS.items()
                if _contains_any(context_lower, terms)
            ),
            None,
        )

    intent = lead.purchase_intent or _intent_from_text(context_lower)
    indicators: list[str] = []
    if lead.engagement_score is not None and lead.engagement_score > 0:
        indicators.append(f"engagement_score:{lead.engagement_score:g}")
    if lead.last_engagement_at is not None:
        indicators.append("prior_engagement")
    if interaction_texts:
        indicators.append(f"recorded_interactions:{len(interaction_texts)}")
    if _contains_any(context_lower, ("request a demo", "schedule a demo", "product demo")):
        indicators.append("demo_interest")
    if _contains_any(context_lower, ("request pricing", "pricing", "quote")):
        indicators.append("pricing_interest")

    organization = lead.organization
    location_parts = [
        lead.city or (organization.headquarters_city if organization else None),
        lead.state or (organization.headquarters_state if organization else None),
        lead.country or (organization.headquarters_country if organization else None),
    ]
    location = ", ".join(part for part in location_parts if part) or entity_location
    product_names = [product.name for product in lead.products]
    if not product_names:
        product_names = [
            product.name
            for product in db.query(Product).all()
            if _normalize_text(product.name) in context_lower
        ]

    return LeadEnrichment(
        organization_name=(
            lead.organization.name if lead.organization else entity_organization
        ),
        organization_type=organization_type,
        location=location,
        therapeutic_area=area,
        product_interest=product_names,
        department=department,
        purchase_intent=intent,
        engagement_indicators=indicators,
        business_potential=_business_potential(lead, intent, indicators),
    )


def _semantic_similarity(left: str, right: str) -> float | None:
    model = _sentence_transformer()
    if model is None or not left.strip() or not right.strip():
        return None
    vectors = model.encode([left, right], normalize_embeddings=True)
    return max(0.0, min(1.0, float(vectors[0] @ vectors[1])))


def _profile(lead: Lead) -> str:
    organization = lead.organization.name if lead.organization else ""
    return " ".join(
        value
        for value in (
            f"{lead.first_name} {lead.last_name}",
            lead.job_title or "",
            organization,
            lead.therapeutic_area or "",
            lead.notes or "",
        )
        if value
    )


def _compare_leads(target: Lead, candidate: Lead) -> tuple[float, list[str]]:
    reasons: list[str] = []
    target_email = _normalize_email(target.email)
    candidate_email = _normalize_email(candidate.email)
    target_phone = _normalize_phone(target.phone)
    candidate_phone = _normalize_phone(candidate.phone)
    if target_email and target_email == candidate_email:
        reasons.append("normalized_email_match")
        return 1.0, reasons
    if target_phone and len(target_phone) >= 7 and target_phone == candidate_phone:
        reasons.append("normalized_phone_match")
        return 0.97, reasons

    target_name = f"{target.first_name} {target.last_name}"
    candidate_name = f"{candidate.first_name} {candidate.last_name}"
    target_org = target.organization.name if target.organization else ""
    candidate_org = candidate.organization.name if candidate.organization else ""
    if (
        _normalize_text(target_name) == _normalize_text(candidate_name)
        and target_org
        and _normalize_text(target_org) == _normalize_text(candidate_org)
    ):
        return 0.92, ["exact_name_and_organization_match"]

    name_score = _similarity(target_name, candidate_name)
    organization_score = _similarity(target_org, candidate_org)
    target_domain = target_email.rsplit("@", 1)[-1] if "@" in target_email else ""
    candidate_domain = candidate_email.rsplit("@", 1)[-1] if "@" in candidate_email else ""
    same_domain = bool(target_domain and target_domain == candidate_domain)

    score = 0.55 * name_score + 0.35 * organization_score + 0.10 * same_domain
    semantic = _semantic_similarity(_profile(target), _profile(candidate))
    if semantic is not None:
        score = 0.8 * score + 0.2 * semantic
        if semantic >= 0.88:
            reasons.append("semantic_profile_similarity")
    if name_score >= 0.82:
        reasons.append(f"fuzzy_name_similarity:{name_score:.2f}")
    if organization_score >= 0.80:
        reasons.append(f"organization_similarity:{organization_score:.2f}")
    if same_domain:
        reasons.append("email_domain_match")
    return min(score, 1.0), reasons


def check_duplicate(db: Session, lead_id: uuid.UUID) -> DuplicateCheckResult:
    """Find the strongest likely duplicate; never merge or modify lead records."""
    target = (
        db.query(Lead)
        .options(joinedload(Lead.organization))
        .filter(Lead.id == lead_id)
        .first()
    )
    if target is None:
        raise NotFoundError("Lead", lead_id)

    candidates = (
        db.query(Lead)
        .options(joinedload(Lead.organization))
        .filter(Lead.id != lead_id)
        .all()
    )
    best: tuple[float, Lead, list[str]] | None = None
    for candidate in candidates:
        confidence, reasons = _compare_leads(target, candidate)
        if best is None or confidence > best[0]:
            best = (confidence, candidate, reasons)

    if best is None:
        return DuplicateCheckResult(
            duplicate_detected=False,
            confidence=0.0,
            matched_lead_id=None,
            matching_reasons=[],
        )

    confidence, candidate, reasons = best
    is_duplicate = confidence >= _DUPLICATE_THRESHOLD
    if not reasons:
        reasons = ["no_strong_match_signal"]
    return DuplicateCheckResult(
        duplicate_detected=is_duplicate,
        confidence=round(confidence, 4),
        matched_lead_id=candidate.id if is_duplicate else None,
        matching_reasons=reasons,
    )
