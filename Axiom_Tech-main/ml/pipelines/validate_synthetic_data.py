"""Data Validation Suite for Synthetic PharmaLead AI Dataset.

Validates primary keys, foreign keys, enum values, missing values,
duplicate consistency, numeric ranges, and realistic relationship sanity
before CSV consumption or PostgreSQL seeding.

Usage:
    python ml/pipelines/validate_synthetic_data.py --data-dir ml/data
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from typing import Any

import pandas as pd

VALID_ENUMS: dict[str, set[str]] = {
    "user_role": {"admin", "manager", "representative"},
    "organization_type": {
        "pharma_manufacturer", "biotech", "cro", "cmo", "hospital",
        "clinic", "research_institute", "distributor", "government", "academic", "other",
    },
    "lead_source": {
        "website", "conference", "referral", "cold_outreach", "inbound_call",
        "webinar", "tradeshow", "partner", "publication", "other",
    },
    "lead_status": {
        "new", "enriched", "qualified", "scored", "assigned", "contacted",
        "engaged", "negotiation", "converted", "disqualified", "lost",
    },
    "lead_priority": {"low", "medium", "high", "critical"},
    "purchase_intent": {"exploring", "evaluating", "ready_to_buy", "renewing"},
    "purchase_timeline": {"immediate", "short_term", "mid_term", "long_term", "exploratory"},
    "interaction_type": {"email", "call", "meeting", "demo", "webinar", "conference", "note", "system"},
    "interaction_direction": {"inbound", "outbound", "system"},
    "opportunity_stage": {"qualification", "needs_analysis", "proposal", "negotiation", "closed_won", "closed_lost"},
    "assignment_method": {"manual", "ai_recommended", "round_robin", "load_balanced", "territory_match"},
}


def validate_dataset(data_dir: str | pathlib.Path = "ml/data") -> dict[str, Any]:
    """Run all validation checks and return a structured result dict."""
    base = pathlib.Path(data_dir)
    required_files = [
        "territories.csv", "users.csv", "representatives.csv", "products.csv",
        "organizations.csv", "leads.csv", "lead_products.csv",
        "lead_interactions.csv", "assignments.csv", "opportunities.csv",
        "ml_leads_features.csv",
    ]
    errors: list[str] = []
    checks_passed: list[str] = []

    for fname in required_files:
        if not (base / fname).exists():
            errors.append(f"Missing required CSV file: {base / fname}")
    if errors:
        return {"passed": False, "errors": errors, "checks_passed": checks_passed}

    dfs = {f.replace(".csv", ""): pd.read_csv(base / f) for f in required_files}

    pk_tables = [
        "territories", "users", "representatives", "products",
        "organizations", "leads", "lead_interactions", "assignments", "opportunities",
    ]
    for tbl in pk_tables:
        df = dfs[tbl]
        if df["id"].isna().any():
            errors.append(f"{tbl}.id contains NULL values")
        elif not df["id"].is_unique:
            errors.append(f"{tbl}.id contains duplicate primary keys")
        else:
            checks_passed.append(f"{tbl}.id unique ({len(df)} rows)")

    non_null_specs = {
        "territories": ["name", "region", "countries"],
        "users": ["email", "hashed_password", "full_name", "role"],
        "representatives": ["user_id"],
        "products": ["name", "sku"],
        "organizations": ["name", "type"],
        "leads": ["first_name", "last_name", "email", "source", "status", "priority"],
        "lead_interactions": ["lead_id", "interaction_type", "direction", "occurred_at"],
        "assignments": ["lead_id", "representative_id", "method"],
        "opportunities": ["lead_id", "representative_id", "title", "stage"],
    }
    for tbl, cols in non_null_specs.items():
        for col in cols:
            null_cnt = int(dfs[tbl][col].isna().sum())
            if null_cnt > 0:
                errors.append(f"{tbl}.{col} has {null_cnt} unexpected NULL values")
    checks_passed.append("Required non-null constraints verified")

    fk_checks = [
        ("representatives", "user_id", "users", "id", False),
        ("representatives", "territory_id", "territories", "id", True),
        ("leads", "organization_id", "organizations", "id", True),
        ("leads", "assigned_representative_id", "representatives", "id", True),
        ("leads", "duplicate_of_id", "leads", "id", True),
        ("lead_products", "lead_id", "leads", "id", False),
        ("lead_products", "product_id", "products", "id", False),
        ("lead_interactions", "lead_id", "leads", "id", False),
        ("lead_interactions", "representative_id", "representatives", "id", True),
        ("assignments", "lead_id", "leads", "id", False),
        ("assignments", "representative_id", "representatives", "id", False),
        ("assignments", "assigned_by_id", "users", "id", True),
        ("opportunities", "lead_id", "leads", "id", False),
        ("opportunities", "representative_id", "representatives", "id", False),
    ]
    for child_tbl, fk_col, parent_tbl, pk_col, nullable in fk_checks:
        series = dfs[child_tbl][fk_col]
        if not nullable and series.isna().any():
            errors.append(f"FK {child_tbl}.{fk_col} has NULLs where non-nullable")
            continue
        non_null_vals = set(series.dropna().astype(str))
        parent_vals = set(dfs[parent_tbl][pk_col].astype(str))
        orphans = non_null_vals - parent_vals
        if orphans:
            errors.append(f"FK {child_tbl}.{fk_col} -> {parent_tbl}.{pk_col} has {len(orphans)} orphan references")
    checks_passed.append(f"All {len(fk_checks)} foreign-key constraints verified")

    enum_checks = [
        ("users", "role", "user_role"),
        ("organizations", "type", "organization_type"),
        ("leads", "source", "lead_source"),
        ("leads", "status", "lead_status"),
        ("leads", "priority", "lead_priority"),
        ("leads", "purchase_intent", "purchase_intent"),
        ("leads", "purchase_timeline", "purchase_timeline"),
        ("lead_interactions", "interaction_type", "interaction_type"),
        ("lead_interactions", "direction", "interaction_direction"),
        ("opportunities", "stage", "opportunity_stage"),
        ("assignments", "method", "assignment_method"),
    ]
    for tbl, col, enum_key in enum_checks:
        vals = set(dfs[tbl][col].dropna().astype(str))
        invalid = vals - VALID_ENUMS[enum_key]
        if invalid:
            errors.append(f"Invalid enum values in {tbl}.{col}: {invalid}")
    checks_passed.append("All PostgreSQL enum values verified")

    leads = dfs["leads"]
    primary_leads = leads[leads["duplicate_of_id"].isna()]
    dup_leads = leads[leads["duplicate_of_id"].notna()]
    if not primary_leads["email"].is_unique:
        errors.append("Primary (non-duplicate) leads contain duplicate emails")
    if len(dup_leads) == 0:
        errors.append("Expected intentional duplicate leads for duplicate detection testing, found 0")
    checks_passed.append(f"Duplicate tracking verified ({len(primary_leads)} primary, {len(dup_leads)} duplicates)")

    ml = dfs["ml_leads_features"]
    if not bool(ml["is_synthetic"].all()):
        errors.append("ml_leads_features.is_synthetic must be True for all rows")
    if not ((ml["engagement_score"] >= 0) & (ml["engagement_score"] <= 100)).all():
        errors.append("engagement_score out of [0, 100] bounds")
    if (ml["estimated_opportunity_value"] <= 0).any():
        errors.append("estimated_opportunity_value must be positive")
    if not dfs["users"]["email"].is_unique:
        errors.append("users.email contains duplicates")
    if not dfs["products"]["sku"].is_unique:
        errors.append("products.sku contains duplicates")

    conv_rate = float(ml["historical_conversion"].mean())
    if not (0.08 <= conv_rate <= 0.45):
        errors.append(f"Unrealistic conversion rate: {conv_rate:.3f}")

    demo_conv = ml.groupby("demo_request")["historical_conversion"].mean()
    if demo_conv.get(1, 0) <= demo_conv.get(0, 1):
        errors.append("Expected demo_request=1 to have higher conversion rate than demo_request=0")

    quote_conv = ml.groupby("quotation_request")["historical_conversion"].mean()
    if quote_conv.get(1, 0) <= quote_conv.get(0, 1):
        errors.append("Expected quotation_request=1 to have higher conversion rate than quotation_request=0")

    intent_conv = ml.groupby("purchase_intent")["historical_conversion"].mean()
    if intent_conv.get("ready_to_buy", 0) <= intent_conv.get("exploring", 1):
        errors.append("Expected ready_to_buy to convert higher than exploring")

    eng_corr = float(ml["engagement_score"].corr(ml["historical_conversion"]))
    if eng_corr <= 0.10:
        errors.append(f"Expected positive correlation between engagement_score and conversion, got {eng_corr:.3f}")

    checks_passed.append(
        f"Relationship sanity verified (conv_rate={conv_rate:.3f}, eng_corr={eng_corr:.3f})"
    )

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "checks_passed": checks_passed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate synthetic PharmaLead AI dataset.")
    parser.add_argument("--data-dir", type=str, default="ml/data", help="Directory containing generated CSVs")
    args = parser.parse_args()

    result = validate_dataset(args.data_dir)
    for msg in result["checks_passed"]:
        print(f"  ✓ {msg}")
    if not result["passed"]:
        for err in result["errors"]:
            print(f"  ✗ ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    print("✓ All validation checks passed.")


if __name__ == "__main__":
    main()

