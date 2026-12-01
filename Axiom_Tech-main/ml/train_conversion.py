"""Train, calibrate, and select the PharmaLead AI conversion prediction model.

Compares:
1. Calibrated Logistic Regression (baseline)
2. Calibrated XGBoost (handling class imbalance via scale_pos_weight + isotonic calibration)

Leakage & Temporal Integrity:
- Sorts primary leads chronologically by ``created_at`` and splits into
  70% train / 15% validation / 15% test (no future-to-past leakage).
- Computes organization historical conversion rate strictly from the training
  split with Bayesian/Laplace smoothing.
- Excludes all outcome, status, priority, and post-assignment columns.
- Fits imputers, scalers, encoders, and calibrators strictly on the training fold.

Evaluates using ROC-AUC, PR-AUC (Average Precision), Brier Score (calibration),
Log Loss, Precision, Recall, F1, and Confusion Matrix.
Saves the winning calibrated pipeline + metadata with Joblib.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from ml.train_scoring import (
    CLASS_TO_INDEX,
    PURCHASE_INTENT_ORDINAL,
    build_preprocessor as build_scoring_preprocessor,
    derive_qualification_target,
    engineer_features as engineer_scoring_features,
)

RAW_NUMERIC_FEATURES = [
    "lead_score",
    "engagement_score",
    "website_visits",
    "webinar_attendance",
    "demo_request",
    "quotation_request",
    "previous_interactions",
    "days_since_last_contact",
    "estimated_opportunity_value",
    "interaction_frequency",
    "avg_sentiment_score",
    "inbound_interaction_ratio",
    "avg_duration_minutes",
    "high_touch_interaction_count",
    "org_historical_conversion_rate",
]

ENGINEERED_NUMERIC_FEATURES = [
    "log_estimated_value",
    "log_previous_interactions",
    "recency_score",
    "high_intent_action_count",
    "purchase_intent_ordinal",
]

NUMERIC_FEATURES = RAW_NUMERIC_FEATURES + ENGINEERED_NUMERIC_FEATURES

CATEGORICAL_FEATURES = [
    "organization_type",
    "organization_size",
    "geography",
    "therapeutic_area",
    "product_interest",
    "product_category",
    "purchase_intent",
    "purchase_timeline",
    "lead_source",
    "consent_status",
]

LEAKAGE_COLUMNS = {
    "lead_id",
    "is_synthetic",
    "is_duplicate",
    "assigned_representative_id",
    "territory_matched",
    "territory_region",
    "historical_conversion",
    "status",
    "priority",
    "created_at",
    "organization_id",
}


def engineer_conversion_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply deterministic row-wise feature engineering for conversion prediction."""
    out = pd.DataFrame(index=df.index)

    for col in RAW_NUMERIC_FEATURES:
        if col in df.columns:
            out[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            out[col] = np.nan

    for col in CATEGORICAL_FEATURES:
        if col in df.columns:
            series = df[col].astype("object").where(df[col].notna(), np.nan)
            out[col] = series.apply(
                lambda v: str(v).strip() if pd.notna(v) and str(v).strip() != "" else np.nan
            )
        else:
            out[col] = np.nan

    est_val = out["estimated_opportunity_value"].fillna(0.0).clip(lower=0.0)
    prev_int = out["previous_interactions"].fillna(0.0).clip(lower=0.0)
    days_last = out["days_since_last_contact"].fillna(30.0).clip(lower=0.0)
    demo_req = out["demo_request"].fillna(0.0).clip(lower=0.0, upper=1.0)
    quote_req = out["quotation_request"].fillna(0.0).clip(lower=0.0, upper=1.0)

    out["log_estimated_value"] = np.log1p(est_val)
    out["log_previous_interactions"] = np.log1p(prev_int)
    out["recency_score"] = 1.0 / (1.0 + days_last / 30.0)
    out["high_intent_action_count"] = demo_req + quote_req

    intent_lower = out["purchase_intent"].apply(lambda v: str(v).lower() if pd.notna(v) else "")
    out["purchase_intent_ordinal"] = intent_lower.map(PURCHASE_INTENT_ORDINAL).fillna(0.0)

    return out[NUMERIC_FEATURES + CATEGORICAL_FEATURES]


def _aggregate_interactions(interactions_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate historical interaction metrics per lead_id."""
    if interactions_df.empty:
        return pd.DataFrame(
            columns=[
                "lead_id",
                "avg_sentiment_score",
                "inbound_interaction_ratio",
                "avg_duration_minutes",
                "high_touch_interaction_count",
            ]
        )

    df = interactions_df.copy()
    df["is_inbound"] = (df["direction"].astype(str).str.lower() == "inbound").astype(float)
    df["is_high_touch"] = (
        df["interaction_type"].astype(str).str.lower().isin({"demo", "meeting", "call"})
    ).astype(float)
    df["sentiment_score"] = pd.to_numeric(df["sentiment_score"], errors="coerce")
    df["duration_minutes"] = pd.to_numeric(df["duration_minutes"], errors="coerce")

    agg = (
        df.groupby("lead_id", as_index=False)
        .agg(
            avg_sentiment_score=("sentiment_score", "mean"),
            inbound_interaction_ratio=("is_inbound", "mean"),
            avg_duration_minutes=("duration_minutes", "mean"),
            high_touch_interaction_count=("is_high_touch", "sum"),
        )
    )
    return agg


def _compute_leak_free_lead_scores(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    leads_status_df: pd.DataFrame,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute upstream 0-100 lead_score fit strictly on train_df (zero val/test leakage)."""
    y_score_train = (
        derive_qualification_target(train_df, leads_status_df)
        .map(CLASS_TO_INDEX)
        .to_numpy()
    )
    scoring_pipe = Pipeline(
        steps=[
            ("preprocessor", build_scoring_preprocessor()),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=random_state,
                ),
            ),
        ]
    )
    X_sc_train = engineer_scoring_features(train_df)
    X_sc_val = engineer_scoring_features(val_df)
    X_sc_test = engineer_scoring_features(test_df)

    scoring_pipe.fit(X_sc_train, y_score_train)
    weights = np.array([0.0, 0.5, 1.0], dtype=float)

    train_scores = np.clip(scoring_pipe.predict_proba(X_sc_train) @ weights * 100.0, 0.0, 100.0)
    val_scores = np.clip(scoring_pipe.predict_proba(X_sc_val) @ weights * 100.0, 0.0, 100.0)
    test_scores = np.clip(scoring_pipe.predict_proba(X_sc_test) @ weights * 100.0, 0.0, 100.0)
    return np.round(train_scores, 2), np.round(val_scores, 2), np.round(test_scores, 2)


def build_preprocessor() -> ColumnTransformer:
    """Create a leak-free ColumnTransformer for conversion features."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
            (
                "onehot",
                OneHotEncoder(
                    handle_unknown="ignore",
                    min_frequency=10,
                    sparse_output=False,
                ),
            ),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def evaluate_binary_model(
    model: Any,
    X: pd.DataFrame,
    y_true: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Evaluate discrimination (ROC-AUC, PR-AUC), calibration (Brier, LogLoss), and F1."""
    y_prob = model.predict_proba(X)[:, 1]
    y_pred = (y_prob >= threshold).astype(int)

    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "log_loss": round(float(log_loss(y_true, y_prob)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "mean_predicted_prob": round(float(np.mean(y_prob)), 4),
        "actual_positive_rate": round(float(np.mean(y_true)), 4),
    }


def train_and_select_conversion(
    data_dir: Path,
    model_dir: Path,
    random_state: int = 42,
) -> dict[str, Any]:
    """Train calibrated baseline and XGBoost conversion models using a temporal split."""
    features_path = data_dir / "ml_leads_features.csv"
    leads_path = data_dir / "leads.csv"
    interactions_path = data_dir / "lead_interactions.csv"

    if not features_path.exists() or not leads_path.exists():
        raise FileNotFoundError(
            f"Expected dataset files in {data_dir}. Run ml/pipelines/synthetic_data_generator.py first."
        )

    raw_df = pd.read_csv(features_path)
    leads_df = pd.read_csv(leads_path, usecols=["id", "organization_id", "created_at", "status"])
    interactions_df = (
        pd.read_csv(interactions_path)
        if interactions_path.exists()
        else pd.DataFrame()
    )

    if "is_duplicate" in raw_df.columns:
        raw_df = raw_df[~raw_df["is_duplicate"].astype(bool)].copy()

    # Merge temporal metadata and interaction aggregates
    df = raw_df.merge(leads_df, left_on="lead_id", right_on="id", how="left")
    inter_agg = _aggregate_interactions(interactions_df)
    df = df.merge(inter_agg, on="lead_id", how="left")

    df["created_at_dt"] = pd.to_datetime(df["created_at"], utc=True, errors="coerce")
    df = df.sort_values("created_at_dt", kind="mergesort").reset_index(drop=True)

    # Compute lead age in weeks relative to dataset reference max date for interaction_frequency
    ref_max_dt = df["created_at_dt"].max()
    lead_age_days = ((ref_max_dt - df["created_at_dt"]).dt.total_seconds() / 86400.0).clip(lower=7.0)
    df["interaction_frequency"] = (
        pd.to_numeric(df["previous_interactions"], errors="coerce").fillna(0.0)
        / (lead_age_days / 7.0)
    )

    # Chronological split: oldest 70% train, next 15% val, newest 15% test
    n_total = len(df)
    train_end = int(0.70 * n_total)
    val_end = int(0.85 * n_total)

    train_df = df.iloc[:train_end].copy()
    val_df = df.iloc[train_end:val_end].copy()
    test_df = df.iloc[val_end:].copy()

    train_scores, val_scores, test_scores = _compute_leak_free_lead_scores(
        train_df, val_df, test_df, leads_df[["id", "status"]], random_state=random_state
    )
    train_df["lead_score"] = train_scores
    val_df["lead_score"] = val_scores
    test_df["lead_score"] = test_scores

    y_train = train_df["historical_conversion"].astype(int).to_numpy()
    y_val = val_df["historical_conversion"].astype(int).to_numpy()
    y_test = test_df["historical_conversion"].astype(int).to_numpy()

    # Organization historical conversion rate computed STRICTLY on train_df (smoothed)
    global_train_rate = float(np.mean(y_train))
    smoothing_m = 5.0
    org_stats = (
        train_df.groupby("organization_id")["historical_conversion"]
        .agg(["sum", "count"])
        .reset_index()
    )
    org_rate_map = {
        str(row["organization_id"]): float(
            (row["sum"] + smoothing_m * global_train_rate) / (row["count"] + smoothing_m)
        )
        for _, row in org_stats.iterrows()
        if pd.notna(row["organization_id"])
    }

    for split_df in (train_df, val_df, test_df):
        split_df["org_historical_conversion_rate"] = (
            split_df["organization_id"]
            .astype(str)
            .map(org_rate_map)
            .fillna(global_train_rate)
        )

    safe_cols = [
        c for c in train_df.columns
        if c not in LEAKAGE_COLUMNS and c not in {"id", "created_at_dt"}
    ]
    X_train = engineer_conversion_features(train_df[safe_cols])
    X_val = engineer_conversion_features(val_df[safe_cols])
    X_test = engineer_conversion_features(test_df[safe_cols])

    n_pos = int(y_train.sum())
    n_neg = int(len(y_train) - n_pos)
    scale_pos_weight = float(n_neg / max(n_pos, 1))

    # 1. Baseline: Calibrated Logistic Regression
    lr_base = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1500,
                    C=1.0,
                    class_weight="balanced",
                    random_state=random_state,
                ),
            ),
        ]
    )
    lr_calibrated = CalibratedClassifierCV(
        estimator=lr_base,
        method="sigmoid",
        cv=5,
    )

    # 2. XGBoost: Imbalance-aware + Isotonic Calibration
    xgb_base = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            (
                "classifier",
                XGBClassifier(
                    n_estimators=260,
                    max_depth=4,
                    learning_rate=0.05,
                    subsample=0.85,
                    colsample_bytree=0.85,
                    reg_lambda=2.0,
                    scale_pos_weight=scale_pos_weight,
                    eval_metric="logloss",
                    random_state=random_state,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    xgb_calibrated = CalibratedClassifierCV(
        estimator=xgb_base,
        method="isotonic",
        cv=5,
    )

    candidates = {
        "logistic_regression_calibrated": lr_calibrated,
        "xgboost_calibrated": xgb_calibrated,
    }

    validation_results: dict[str, dict[str, Any]] = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        validation_results[name] = evaluate_binary_model(model, X_val, y_val)

    # Select best model on validation ROC-AUC (tiebreaker: lower Brier score)
    best_model_name = max(
        validation_results.keys(),
        key=lambda k: (
            validation_results[k]["roc_auc"],
            -validation_results[k]["brier_score"],
        ),
    )
    best_model = candidates[best_model_name]
    test_results = evaluate_binary_model(best_model, X_test, y_test)

    # Fit a standalone preprocessor on X_train for SHAP background & feature names
    first_fold_pipeline = best_model.calibrated_classifiers_[0].estimator
    fitted_preprocessor: ColumnTransformer = first_fold_pipeline.named_steps["preprocessor"]
    transformed_feature_names = list(fitted_preprocessor.get_feature_names_out())
    X_train_transformed = fitted_preprocessor.transform(X_train)
    rng = np.random.default_rng(random_state)
    bg_size = min(200, X_train_transformed.shape[0])
    bg_indices = rng.choice(X_train_transformed.shape[0], size=bg_size, replace=False)
    shap_background = X_train_transformed[bg_indices]

    model_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = model_dir / "conversion_model.joblib"
    metrics_path = model_dir / "conversion_metrics.json"

    artifact = {
        "model": best_model,
        "model_name": best_model_name,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "transformed_feature_names": transformed_feature_names,
        "shap_background": shap_background,
        "org_rate_map": org_rate_map,
        "global_conversion_rate": global_train_rate,
        "scale_pos_weight": round(scale_pos_weight, 4),
        "validation_metrics": validation_results,
        "test_metrics": test_results,
        "temporal_split": {
            "train_start": str(train_df["created_at_dt"].min()),
            "train_end": str(train_df["created_at_dt"].max()),
            "val_start": str(val_df["created_at_dt"].min()),
            "val_end": str(val_df["created_at_dt"].max()),
            "test_start": str(test_df["created_at_dt"].min()),
            "test_end": str(test_df["created_at_dt"].max()),
            "train_samples": len(train_df),
            "val_samples": len(val_df),
            "test_samples": len(test_df),
        },
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(artifact, artifact_path)

    report = {
        "selected_model": best_model_name,
        "temporal_split": artifact["temporal_split"],
        "class_balance": {
            "train_positive_rate": round(global_train_rate, 4),
            "scale_pos_weight": round(scale_pos_weight, 4),
        },
        "validation_results": validation_results,
        "test_results": test_results,
        "artifact_path": str(artifact_path),
        "trained_at": artifact["trained_at"],
    }
    metrics_path.write_text(json.dumps(report, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train PharmaLead AI conversion prediction model.")
    parser.add_argument("--data-dir", type=Path, default=Path("ml/data"))
    parser.add_argument("--model-dir", type=Path, default=Path("ml/models"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    report = train_and_select_conversion(args.data_dir, args.model_dir, random_state=args.seed)
    print(f"Selected Conversion Model: {report['selected_model']}")
    print("\nValidation Comparison (Temporal Split):")
    for name, m in report["validation_results"].items():
        print(
            f"  - {name:30s} | ROC-AUC={m['roc_auc']:.4f} | PR-AUC={m['pr_auc']:.4f} | "
            f"Brier={m['brier_score']:.4f} | LogLoss={m['log_loss']:.4f} | F1={m['f1']:.4f}"
        )
    tm = report["test_results"]
    print(
        f"\nHeld-out Temporal Test ({report['selected_model']}): "
        f"ROC-AUC={tm['roc_auc']:.4f}, PR-AUC={tm['pr_auc']:.4f}, "
        f"Brier={tm['brier_score']:.4f}, LogLoss={tm['log_loss']:.4f}, F1={tm['f1']:.4f}"
    )
    print(f"Confusion Matrix: {tm['confusion_matrix']}")
    print(f"Saved model artifact to {report['artifact_path']}")


if __name__ == "__main__":
    main()
