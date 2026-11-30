"""SHAP-based explainability for PharmaLead AI lead qualification & scoring."""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import shap

from ml.predict_scoring import DEFAULT_MODEL_PATH, load_scoring_artifact, predict_lead_score
from ml.train_scoring import CATEGORICAL_FEATURES, NUMERIC_FEATURES, engineer_features

FEATURE_DISPLAY_NAMES: dict[str, str] = {
    "engagement_score": "Engagement Score",
    "website_visits": "Website Visits",
    "webinar_attendance": "Webinar Attendance",
    "demo_request": "Demo Request",
    "quotation_request": "Quotation Request",
    "previous_interactions": "Historical Interactions",
    "days_since_last_contact": "Days Since Last Contact",
    "estimated_opportunity_value": "Estimated Opportunity Value",
    "log_estimated_value": "Log Opportunity Value",
    "log_previous_interactions": "Log Interaction Count",
    "recency_score": "Contact Recency",
    "high_intent_action_count": "High-Intent Actions (Demo/Quote)",
    "engagement_velocity": "Engagement Velocity",
    "purchase_intent_ordinal": "Purchase Intent Level",
    "organization_size_ordinal": "Organization Size Tier",
    "organization_type": "Organization Type",
    "organization_size": "Organization Size",
    "geography": "Geography",
    "therapeutic_area": "Therapeutic Area",
    "product_interest": "Product Interest",
    "product_category": "Product Category",
    "purchase_intent": "Purchase Intent",
    "purchase_timeline": "Purchase Timeline",
    "lead_source": "Lead Source",
    "consent_status": "Consent Status",
}


@lru_cache(maxsize=2)
def _build_explainer(model_path: str) -> Any:
    """Create and cache the SHAP explainer for the saved classifier."""
    artifact = load_scoring_artifact(model_path)
    pipeline = artifact["pipeline"]
    classifier = pipeline.named_steps["classifier"]
    model_name = artifact["model_name"]
    background = artifact.get("shap_background")

    if model_name in {"xgboost", "random_forest"}:
        return shap.TreeExplainer(classifier)
    return shap.LinearExplainer(classifier, background)


def _extract_composite_shap_vector(shap_values: Any) -> np.ndarray:
    """Extract score-aligned SHAP values (0.5 * MEDIUM + 1.0 * HIGH) for a single row."""
    if isinstance(shap_values, list):
        # List of (n_samples, n_features) arrays per class
        med_vals = np.asarray(shap_values[1])[0]
        high_vals = np.asarray(shap_values[2])[0]
        return 0.5 * med_vals + 1.0 * high_vals

    arr = np.asarray(shap_values)
    if arr.ndim == 3:
        # Shape: (n_samples, n_features, n_classes)
        return 0.5 * arr[0, :, 1] + 1.0 * arr[0, :, 2]
    if arr.ndim == 2:
        # Fallback if binary or single-output
        return arr[0]
    return arr


def _map_transformed_to_base_feature(transformed_name: str) -> str:
    """Map a ColumnTransformer output name back to its base feature name."""
    if transformed_name.startswith("num__"):
        return transformed_name[len("num__") :]
    if transformed_name.startswith("cat__"):
        suffix = transformed_name[len("cat__") :]
        for cat in sorted(CATEGORICAL_FEATURES, key=len, reverse=True):
            if suffix.startswith(f"{cat}_"):
                return cat
        return suffix
    return transformed_name


def _format_feature_value(feature: str, row: pd.Series) -> Any:
    """Return a clean JSON-serializable feature value for explanation output."""
    if feature not in row.index:
        return None
    val = row[feature]
    if pd.isna(val):
        return None
    if feature in {"demo_request", "quotation_request"}:
        return bool(int(val))
    if isinstance(val, (np.floating, float)):
        return round(float(val), 2)
    if isinstance(val, (np.integer, int)):
        return int(val)
    return str(val)


def explain_lead_score(
    lead_features: dict[str, Any],
    model_path: str | Path = DEFAULT_MODEL_PATH,
    top_k: int = 5,
) -> dict[str, Any]:
    """Compute prediction and SHAP-based positive/negative drivers for a lead."""
    resolved_path = str(Path(model_path).resolve())
    prediction = predict_lead_score(lead_features, model_path=resolved_path)

    artifact = load_scoring_artifact(resolved_path)
    pipeline = artifact["pipeline"]
    preprocessor = pipeline.named_steps["preprocessor"]
    transformed_names: list[str] = artifact.get("transformed_feature_names") or list(
        preprocessor.get_feature_names_out()
    )

    engineered_df = engineer_features(pd.DataFrame([lead_features]))
    X_transformed = preprocessor.transform(engineered_df)

    explainer = _build_explainer(resolved_path)
    raw_shap = explainer.shap_values(X_transformed)
    composite_shap = _extract_composite_shap_vector(raw_shap)

    # Aggregate one-hot encoded columns back to base feature names
    grouped_impacts: dict[str, float] = defaultdict(float)
    for col_name, shap_val in zip(transformed_names, composite_shap):
        base_name = _map_transformed_to_base_feature(col_name)
        grouped_impacts[base_name] += float(shap_val)

    row_series = engineered_df.iloc[0]
    positive_factors: list[dict[str, Any]] = []
    negative_factors: list[dict[str, Any]] = []

    for feature, impact in grouped_impacts.items():
        if abs(impact) < 1e-4:
            continue
        item = {
            "feature": feature,
            "label": FEATURE_DISPLAY_NAMES.get(feature, feature.replace("_", " ").title()),
            "value": _format_feature_value(feature, row_series),
            "impact": round(float(impact), 4),
        }
        if impact > 0:
            positive_factors.append(item)
        else:
            negative_factors.append(item)

    positive_factors.sort(key=lambda x: x["impact"], reverse=True)
    negative_factors.sort(key=lambda x: x["impact"])

    top_pos = positive_factors[:top_k]
    top_neg = negative_factors[:top_k]

    pos_text = ", ".join(f"{f['label']} ({f['value']})" for f in top_pos[:3]) or "none"
    neg_text = ", ".join(f"{f['label']} ({f['value']})" for f in top_neg[:2]) or "none"
    summary = (
        f"Lead received a score of {prediction['score']}/100 "
        f"({prediction['qualification']} qualification, "
        f"{round(prediction['model_confidence'] * 100, 1)}% confidence). "
        f"Key positive drivers: {pos_text}. "
        f"Key negative drivers: {neg_text}."
    )

    return {
        "score": prediction["score"],
        "qualification": prediction["qualification"],
        "model_confidence": prediction["model_confidence"],
        "class_probabilities": prediction["class_probabilities"],
        "top_positive_factors": top_pos,
        "top_negative_factors": top_neg,
        "summary": summary,
        "model_name": prediction["model_name"],
    }
