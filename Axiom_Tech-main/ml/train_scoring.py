"""Train, evaluate, and select the PharmaLead AI lead qualification & scoring model.

Experiments with:
1. Logistic Regression (baseline)
2. Random Forest
3. XGBoost

Prevents data leakage by:
- Excluding all post-qualification / outcome / identifier columns from features.
- Performing a stratified train / validation / test split (70% / 15% / 15%) BEFORE
  any imputation, scaling, or encoding.
- Fitting preprocessing transformers exclusively on the training split inside
  scikit-learn Pipelines.
- Selecting the winning model strictly on validation performance (macro F1,
  with ROC-AUC as tiebreaker), then reporting final metrics on the held-out
  test split.

Saves the winning Pipeline and metadata with Joblib to ``ml/models/``.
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
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

QUALIFICATION_CLASSES = ["LOW", "MEDIUM", "HIGH"]
CLASS_TO_INDEX = {label: idx for idx, label in enumerate(QUALIFICATION_CLASSES)}
INDEX_TO_CLASS = {idx: label for idx, label in enumerate(QUALIFICATION_CLASSES)}

PURCHASE_INTENT_ORDINAL = {
    "exploring": 1.0,
    "evaluating": 2.0,
    "renewing": 3.0,
    "ready_to_buy": 4.0,
}

ORG_SIZE_ORDINAL = {
    "small": 1.0,
    "medium": 2.0,
    "large": 3.0,
    "enterprise": 4.0,
}

RAW_NUMERIC_FEATURES = [
    "engagement_score",
    "website_visits",
    "webinar_attendance",
    "demo_request",
    "quotation_request",
    "previous_interactions",
    "days_since_last_contact",
    "estimated_opportunity_value",
]

ENGINEERED_NUMERIC_FEATURES = [
    "log_estimated_value",
    "log_previous_interactions",
    "recency_score",
    "high_intent_action_count",
    "engagement_velocity",
    "purchase_intent_ordinal",
    "organization_size_ordinal",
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

ALL_INPUT_FEATURES = RAW_NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Explicitly excluded to prevent target / post-assignment leakage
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
}


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply deterministic, row-wise feature engineering without cross-row leakage."""
    out = pd.DataFrame(index=df.index)

    for col in RAW_NUMERIC_FEATURES:
        if col in df.columns:
            out[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            out[col] = np.nan

    for col in CATEGORICAL_FEATURES:
        if col in df.columns:
            series = df[col].astype("object").where(df[col].notna(), np.nan)
            out[col] = series.apply(lambda v: str(v).strip() if pd.notna(v) and str(v).strip() != "" else np.nan)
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
    out["engagement_velocity"] = prev_int / (1.0 + days_last / 30.0)

    intent_lower = out["purchase_intent"].apply(lambda v: str(v).lower() if pd.notna(v) else "")
    size_lower = out["organization_size"].apply(lambda v: str(v).lower() if pd.notna(v) else "")
    out["purchase_intent_ordinal"] = intent_lower.map(PURCHASE_INTENT_ORDINAL).fillna(0.0)
    out["organization_size_ordinal"] = size_lower.map(ORG_SIZE_ORDINAL).fillna(0.0)

    return out[NUMERIC_FEATURES + CATEGORICAL_FEATURES]


def derive_qualification_target(
    features_df: pd.DataFrame,
    leads_df: pd.DataFrame,
) -> pd.Series:
    """Derive 3-class qualification labels (LOW, MEDIUM, HIGH) from downstream CRM outcomes.

    Ground-truth mapping (using outcome columns excluded from X):
    - HIGH: converted (historical_conversion == 1) or reached negotiation
    - MEDIUM: non-converted leads in qualified / engaged / contacted stages
    - LOW: non-converted leads in early, stalled, lost, or disqualified stages
    """
    merged = features_df[["lead_id", "historical_conversion"]].merge(
        leads_df[["id", "status"]],
        left_on="lead_id",
        right_on="id",
        how="left",
    )
    status = merged["status"].fillna("new").astype(str).str.lower()
    converted = merged["historical_conversion"].fillna(0).astype(int)

    labels = np.where(
        (converted == 1) | (status == "negotiation"),
        "HIGH",
        np.where(
            status.isin(["qualified", "engaged", "contacted"]),
            "MEDIUM",
            "LOW",
        ),
    )
    return pd.Series(labels, index=features_df.index, name="qualification")


def build_preprocessor() -> ColumnTransformer:
    """Create a leak-free ColumnTransformer for numeric and categorical features."""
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


def build_candidate_models(random_state: int = 42) -> dict[str, Any]:
    """Instantiate the three candidate classifiers."""
    return {
        "logistic_regression": LogisticRegression(
            max_iter=1500,
            C=1.0,
            class_weight="balanced",
            random_state=random_state,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=14,
            min_samples_leaf=5,
            min_samples_split=10,
            class_weight="balanced",
            random_state=random_state,
            n_jobs=-1,
        ),
        "xgboost": XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=1.5,
            objective="multi:softprob",
            num_class=len(QUALIFICATION_CLASSES),
            eval_metric="mlogloss",
            random_state=random_state,
            n_jobs=-1,
        ),
    }


def evaluate_model(
    pipeline: Pipeline,
    X: pd.DataFrame,
    y_true_idx: np.ndarray,
) -> dict[str, Any]:
    """Compute precision, recall, F1, ROC-AUC (OvR), accuracy, and confusion matrix."""
    y_pred_idx = pipeline.predict(X)
    y_proba = pipeline.predict_proba(X)

    metrics: dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_true_idx, y_pred_idx)), 4),
        "precision_macro": round(float(precision_score(y_true_idx, y_pred_idx, average="macro", zero_division=0)), 4),
        "precision_weighted": round(float(precision_score(y_true_idx, y_pred_idx, average="weighted", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true_idx, y_pred_idx, average="macro", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_true_idx, y_pred_idx, average="weighted", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true_idx, y_pred_idx, average="macro", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_true_idx, y_pred_idx, average="weighted", zero_division=0)), 4),
        "roc_auc_ovr_macro": round(
            float(roc_auc_score(y_true_idx, y_proba, multi_class="ovr", average="macro")), 4
        ),
        "roc_auc_ovr_weighted": round(
            float(roc_auc_score(y_true_idx, y_proba, multi_class="ovr", average="weighted")), 4
        ),
        "confusion_matrix": confusion_matrix(y_true_idx, y_pred_idx).tolist(),
        "classification_report": classification_report(
            y_true_idx,
            y_pred_idx,
            target_names=QUALIFICATION_CLASSES,
            output_dict=True,
            zero_division=0,
        ),
    }
    return metrics


def train_and_select(
    data_dir: Path,
    model_dir: Path,
    random_state: int = 42,
) -> dict[str, Any]:
    """Run full training, validation comparison, test evaluation, and Joblib persistence."""
    features_path = data_dir / "ml_leads_features.csv"
    leads_path = data_dir / "leads.csv"
    if not features_path.exists() or not leads_path.exists():
        raise FileNotFoundError(
            f"Expected dataset files in {data_dir}. Run ml/pipelines/synthetic_data_generator.py first."
        )

    raw_features_df = pd.read_csv(features_path)
    leads_df = pd.read_csv(leads_path)

    # Filter out duplicates if any
    if "is_duplicate" in raw_features_df.columns:
        raw_features_df = raw_features_df[~raw_features_df["is_duplicate"].astype(bool)].copy()

    y_labels = derive_qualification_target(raw_features_df, leads_df)
    y_idx = y_labels.map(CLASS_TO_INDEX).to_numpy()

    # Drop all leakage columns before feature engineering
    safe_cols = [c for c in raw_features_df.columns if c not in LEAKAGE_COLUMNS]
    X_full = engineer_features(raw_features_df[safe_cols])

    # 70% train, 15% validation, 15% test — stratified before any fitting
    X_train, X_temp, y_train, y_temp = train_test_split(
        X_full,
        y_idx,
        test_size=0.30,
        stratify=y_idx,
        random_state=random_state,
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=0.50,
        stratify=y_temp,
        random_state=random_state,
    )

    candidates = build_candidate_models(random_state=random_state)
    validation_results: dict[str, dict[str, Any]] = {}
    trained_pipelines: dict[str, Pipeline] = {}

    train_sample_weights = compute_sample_weight(class_weight="balanced", y=y_train)

    for name, estimator in candidates.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator),
            ]
        )
        if name == "xgboost":
            pipeline.fit(X_train, y_train, classifier__sample_weight=train_sample_weights)
        else:
            pipeline.fit(X_train, y_train)
        val_metrics = evaluate_model(pipeline, X_val, y_val)
        validation_results[name] = val_metrics
        trained_pipelines[name] = pipeline

    # Select best model strictly based on validation macro F1 (tiebreaker: ROC-AUC OvR macro)
    best_model_name = max(
        validation_results.keys(),
        key=lambda k: (
            validation_results[k]["f1_macro"],
            validation_results[k]["roc_auc_ovr_macro"],
        ),
    )
    best_pipeline = trained_pipelines[best_model_name]
    test_metrics = evaluate_model(best_pipeline, X_test, y_test)

    # Extract transformed feature names and background sample for SHAP
    preprocessor: ColumnTransformer = best_pipeline.named_steps["preprocessor"]
    transformed_feature_names = list(preprocessor.get_feature_names_out())
    X_train_transformed = preprocessor.transform(X_train)
    rng = np.random.default_rng(random_state)
    bg_size = min(200, X_train_transformed.shape[0])
    bg_indices = rng.choice(X_train_transformed.shape[0], size=bg_size, replace=False)
    shap_background = X_train_transformed[bg_indices]

    model_dir.mkdir(parents=True, exist_ok=True)
    model_artifact_path = model_dir / "lead_scoring_model.joblib"
    metrics_path = model_dir / "lead_scoring_metrics.json"

    class_distribution = {
        label: int((y_idx == idx).sum()) for idx, label in enumerate(QUALIFICATION_CLASSES)
    }

    artifact = {
        "pipeline": best_pipeline,
        "model_name": best_model_name,
        "classes": QUALIFICATION_CLASSES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "raw_numeric_features": RAW_NUMERIC_FEATURES,
        "transformed_feature_names": transformed_feature_names,
        "shap_background": shap_background,
        "validation_metrics": validation_results,
        "test_metrics": test_metrics,
        "dataset_summary": {
            "total_samples": int(len(X_full)),
            "train_samples": int(len(X_train)),
            "val_samples": int(len(X_val)),
            "test_samples": int(len(X_test)),
            "class_distribution": class_distribution,
        },
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(artifact, model_artifact_path)

    report = {
        "selected_model": best_model_name,
        "classes": QUALIFICATION_CLASSES,
        "dataset_summary": artifact["dataset_summary"],
        "validation_results": validation_results,
        "test_results": test_metrics,
        "artifact_path": str(model_artifact_path),
        "trained_at": artifact["trained_at"],
    }
    metrics_path.write_text(json.dumps(report, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train PharmaLead AI lead scoring model.")
    parser.add_argument("--data-dir", type=Path, default=Path("ml/data"))
    parser.add_argument("--model-dir", type=Path, default=Path("ml/models"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    report = train_and_select(args.data_dir, args.model_dir, random_state=args.seed)
    print(f"Selected Model: {report['selected_model']}")
    print("\nValidation Comparison:")
    for name, m in report["validation_results"].items():
        print(
            f"  - {name:20s} | F1(macro)={m['f1_macro']:.4f} | "
            f"Precision={m['precision_macro']:.4f} | Recall={m['recall_macro']:.4f} | "
            f"ROC-AUC={m['roc_auc_ovr_macro']:.4f}"
        )
    tm = report["test_results"]
    print(
        f"\nHeld-out Test ({report['selected_model']}): "
        f"F1(macro)={tm['f1_macro']:.4f}, Precision={tm['precision_macro']:.4f}, "
        f"Recall={tm['recall_macro']:.4f}, ROC-AUC={tm['roc_auc_ovr_macro']:.4f}"
    )
    print(f"Confusion Matrix (rows=true, cols=pred {QUALIFICATION_CLASSES}): {tm['confusion_matrix']}")
    print(f"Saved model artifact to {report['artifact_path']}")


if __name__ == "__main__":
    main()
