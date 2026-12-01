"""Basic Exploratory Data Analysis (EDA) for Synthetic PharmaLead AI Dataset.

Computes summary statistics, feature distributions, conversion rates across
key segments, and feature-target correlations without training final ML models.

Usage:
    python ml/pipelines/eda_synthetic_data.py --data-dir ml/data
"""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

import pandas as pd


def run_eda(data_dir: str | pathlib.Path = "ml/data") -> dict[str, Any]:
    """Compute EDA statistics and write eda_report.json."""
    base = pathlib.Path(data_dir)
    ml = pd.read_csv(base / "ml_leads_features.csv")
    orgs = pd.read_csv(base / "organizations.csv")
    reps = pd.read_csv(base / "representatives.csv")
    products = pd.read_csv(base / "products.csv")
    territories = pd.read_csv(base / "territories.csv")
    leads = pd.read_csv(base / "leads.csv")
    interactions = pd.read_csv(base / "lead_interactions.csv")
    opportunities = pd.read_csv(base / "opportunities.csv")

    numeric_cols = [
        "engagement_score",
        "website_visits",
        "webinar_attendance",
        "previous_interactions",
        "days_since_last_contact",
        "estimated_opportunity_value",
    ]

    summary_stats = {}
    for col in numeric_cols:
        s = ml[col]
        summary_stats[col] = {
            "mean": round(float(s.mean()), 2),
            "std": round(float(s.std()), 2),
            "min": round(float(s.min()), 2),
            "median": round(float(s.median()), 2),
            "max": round(float(s.max()), 2),
        }

    correlations = {
        col: round(float(ml[col].corr(ml["historical_conversion"])), 4)
        for col in numeric_cols + ["demo_request", "quotation_request", "territory_matched"]
    }

    conv_by_intent = (
        ml.groupby("purchase_intent")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )
    conv_by_source = (
        ml.groupby("lead_source")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )
    conv_by_org_type = (
        ml.groupby("organization_type")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )
    conv_by_demo = (
        ml.groupby("demo_request")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )
    conv_by_quote = (
        ml.groupby("quotation_request")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )
    conv_by_consent = (
        ml.groupby("consent_status")["historical_conversion"]
        .agg(["count", "mean"])
        .round(4)
        .to_dict(orient="index")
    )

    report: dict[str, Any] = {
        "disclaimer": "100% SYNTHETIC DATA — EDA report for development & ML experimentation only.",
        "entity_counts": {
            "territories": int(len(territories)),
            "representatives": int(len(reps)),
            "products": int(len(products)),
            "organizations": int(len(orgs)),
            "leads_total": int(len(leads)),
            "leads_primary": int(len(ml)),
            "leads_duplicates": int(leads["duplicate_of_id"].notna().sum()),
            "lead_interactions": int(len(interactions)),
            "opportunities": int(len(opportunities)),
        },
        "overall_conversion_rate": round(float(ml["historical_conversion"].mean()), 4),
        "numeric_summary": summary_stats,
        "correlations_with_conversion": correlations,
        "conversion_by_purchase_intent": conv_by_intent,
        "conversion_by_demo_request": conv_by_demo,
        "conversion_by_quotation_request": conv_by_quote,
        "conversion_by_consent_status": conv_by_consent,
        "conversion_by_lead_source": conv_by_source,
        "conversion_by_organization_type": conv_by_org_type,
        "lead_status_distribution": leads["status"].value_counts().to_dict(),
        "opportunity_stage_distribution": opportunities["stage"].value_counts().to_dict(),
    }

    (base / "eda_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run EDA on synthetic PharmaLead AI dataset.")
    parser.add_argument("--data-dir", type=str, default="ml/data", help="Directory containing generated CSVs")
    args = parser.parse_args()

    report = run_eda(args.data_dir)
    print("✓ Synthetic Dataset EDA Summary")
    print("  Entity Counts:", json.dumps(report["entity_counts"], indent=2))
    print(f"  Overall Conversion Rate: {report['overall_conversion_rate']:.2%}")
    print("  Correlations with historical_conversion:")
    for k, v in report["correlations_with_conversion"].items():
        print(f"    - {k}: {v:+.4f}")
    print(f"  Full report written to {args.data_dir}/eda_report.json")


if __name__ == "__main__":
    main()

