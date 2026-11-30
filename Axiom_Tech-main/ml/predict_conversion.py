"""Conversion probability inference and SHAP explainability for PharmaLead AI."""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

from ml.train_conversion import CATEGORICAL_FEATURES, engineer_conversion_features

DEFAULT_CONVERSION_MODEL_PATH = (
    Path(__file__).resolve().parent / "models" / "conversion_model.joblib"
)

CONVERSION_FEATURE_LABELS: dict[str, str] = {
    "lead_score": "Lead Qualification Score",
    "engagement_score": "Engagement Score",
    "website_visits": "Website Visits",
    "webinar_attendance": "Webinar Attendance",
    "demo_request": "Demo Request",
    "quotation_request": "Quotation Request",
    "previous_interactions": "Historical Interactions",
    "days_since_last_contact": "Days Since Last Contact",
    "estimated_opportunity_value": "Estimated Opportunity Value",
    "interaction_frequency": "Interaction Frequency (per week)",
    "avg_sentiment_score": "Average Interaction Sentiment",
    "inbound_interaction_ratio": "Inbound Interaction Ratio",
    "avg_duration_minutes": "Average Interaction Duration (min)",
    "high_touch_interaction_count": "High-Touch Interactions (Demo/Meeting/Call)",
    "org_historical_conversion_rate": "Organization Historical Conversion Rate",
    "log_estimated_value": "Log Opportunity Value",
    "log_previous_interactions": "Log Interaction Count",
    "recency_score": "Contact Recency",
    "high_intent_action_count": "High-Intent Actions (Demo/Quote)",
    "purchase_intent_ordinal": "Purchase Intent Level",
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
def load_conversion_artifact(
    model_path: str | Path = DEFAULT_CONVERSION_MODEL_PATH,
) -> dict[str, Any]:
    """Load and cache the Joblib conversion prediction artifact."""
    resolved = Path(model_path).resolve()
    if not resolved.exists():
        raise FileNotFoundError(
            f"Conversion model artifact not found at {resolved}. "
            "Run `python -m ml.train_conversion` to train and save it."
        )
    return joblib.load(resolved)


def _compute_risk_level(conversion_probability: float) -> str:
    """Map conversion probability to non-conversion risk level."""
    if conversion_probability >= 0.65:
        return "LOW"
    if conversion_probability >= 0.35:
        return "MEDIUM"
    return "HIGH"


@lru_cache(maxsize=2)
def _build_fold_explainers(model_path: str) -> list[tuple[Any, Any]]:
    """Build SHAP explainers for each calibrated CV fold's underlying pipeline."""
    artifact = load_conversion_artifact(model_path)
    calibrated = artifact["model"]
    model_name = artifact["model_name"]
    background = artifact.get("shap_background")

    fold_explainers: list[tuple[Any, Any]] = []
    for cal_clf in calibrated.calibrated_classifiers_:
        fold_pipeline = cal_clf.estimator
        preprocessor = fold_pipeline.named_steps["preprocessor"]
        classifier = fold_pipeline.named_steps["classifier"]
        if "xgboost" in model_name:
            explainer = shap.TreeExplainer(classifier)
        else:
            explainer = shap.LinearExplainer(classifier, background)
        fold_explainers.append((preprocessor, explainer))
    return fold_explainers


def _map_transformed_to_base_feature(transformed_name: str) -> str:
    if transformed_name.startswith("num__"):
        return transformed_name[len("num__") :]
    if transformed_name.startswith("cat__"):
        suffix = transformed_name[len("cat__") :]
        for cat in sorted(CATEGORICAL_FEATURES, key=len, reverse=True):
            if suffix.startswith(f"{cat}_"):
                return cat
        return suffix
    return transformed_name


def _extract_binary_shap_row(shap_values: Any) -> np.ndarray:
    if isinstance(shap_values, list):
        return np.asarray(shap_values[-1])[0]
    arr = np.asarray(shap_values)
    if arr.ndim == 3:
        return arr[0, :, -1]
    if arr.ndim == 2:
        return arr[0]
    return arr


def _format_value(feature: str, row: pd.Series) -> Any:
    if feature not in row.index:
        return None
    val = row[feature]
    if pd.isna(val):
        return None
    if feature in {"demo_request", "quotation_request"}:
        return bool(int(val))
    if isinstance(val, (np.floating, float)):
        return round(float(val), 4)
    if isinstance(val, (np.integer, int)):
        return int(val)
    return str(val)


def predict_conversion(
    lead_features: dict[str, Any],
    model_path: str | Path = DEFAULT_CONVERSION_MODEL_PATH,
    top_k: int = 6,
) -> dict[str, Any]:
    """Predict calibrated conversion probability, percentage, risk level, and SHAP factors."""
    resolved_path = str(Path(model_path).resolve())
    artifact = load_conversion_artifact(resolved_path)
    model = artifact["model"]

    features = dict(lead_features)
    if features.get("org_historical_conversion_rate") is None:
        org_id = features.get("organization_id")
        org_map = artifact.get("org_rate_map", {})
        features["org_historical_conversion_rate"] = org_map.get(
            str(org_id) if org_id is not None else "",
            artifact.get("global_conversion_rate", 0.30),
        )

    engineered_df = engineer_conversion_features(pd.DataFrame([features]))
    proba = float(model.predict_proba(engineered_df)[0, 1])
    proba_clamped = round(float(np.clip(proba, 0.0, 1.0)), 4)
    percentage = round(proba_clamped * 100.0, 2)
    risk_level = _compute_risk_level(proba_clamped)

    # Average SHAP contributions across calibrated CV fold estimators
    fold_explainers = _build_fold_explainers(resolved_path)
    grouped_impacts: dict[str, float] = defaultdict(float)
    n_folds = len(fold_explainers)

    for preprocessor, explainer in fold_explainers:
        X_trans = preprocessor.transform(engineered_df)
        feat_names = list(preprocessor.get_feature_names_out())
        raw_shap = explainer.shap_values(X_trans)
        shap_vec = _extract_binary_shap_row(raw_shap)
        for col_name, val in zip(feat_names, shap_vec):
            base_name = _map_transformed_to_base_feature(col_name)
            grouped_impacts[base_name] += float(val) / n_folds

    row_series = engineered_df.iloc[0]
    factors: list[dict[str, Any]] = []
    for feature, impact in grouped_impacts.items():
        if abs(impact) < 1e-4:
            continue
        factors.append(
            {
                "feature": feature,
                "label": CONVERSION_FEATURE_LABELS.get(
                    feature, feature.replace("_", " ").title()
                ),
                "value": _format_value(feature, row_series),
                "impact": round(float(impact), 4),
                "direction": "positive" if impact > 0 else "negative",
            }
        )

    factors.sort(key=lambda item: abs(item["impact"]), reverse=True)
    top_factors = factors[:top_k]

    return {
        "conversion_probability": proba_clamped,
        "conversion_percentage": percentage,
        "risk_level": risk_level,
        "top_factors": top_factors,
        "model_name": artifact["model_name"],
    }
