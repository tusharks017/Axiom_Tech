"""Inference module for PharmaLead AI lead qualification & 0-100 scoring."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.train_scoring import QUALIFICATION_CLASSES, engineer_features

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "models" / "lead_scoring_model.joblib"


@lru_cache(maxsize=2)
def load_scoring_artifact(model_path: str | Path = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    """Load and cache the Joblib scoring model artifact."""
    resolved = Path(model_path).resolve()
    if not resolved.exists():
        raise FileNotFoundError(
            f"Lead scoring model artifact not found at {resolved}. "
            "Run `python -m ml.train_scoring` to train and save it."
        )
    return joblib.load(resolved)


def compute_normalized_score(proba: np.ndarray) -> float:
    """Map 3-class probabilities [P(LOW), P(MEDIUM), P(HIGH)] onto a 0-100 scale."""
    weights = np.array([0.0, 0.5, 1.0], dtype=float)
    raw = float(np.dot(proba, weights) * 100.0)
    return round(float(np.clip(raw, 0.0, 100.0)), 2)


def predict_lead_score(
    lead_features: dict[str, Any],
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> dict[str, Any]:
    """Predict qualification tier (LOW/MEDIUM/HIGH), 0-100 score, and confidence."""
    artifact = load_scoring_artifact(str(Path(model_path).resolve()))
    pipeline = artifact["pipeline"]
    classes: list[str] = artifact.get("classes", QUALIFICATION_CLASSES)

    raw_df = pd.DataFrame([lead_features])
    X = engineer_features(raw_df)
    proba = pipeline.predict_proba(X)[0]

    pred_idx = int(np.argmax(proba))
    qualification = classes[pred_idx]
    confidence = round(float(proba[pred_idx]), 4)
    score = compute_normalized_score(proba)

    return {
        "score": score,
        "qualification": qualification,
        "model_confidence": confidence,
        "class_probabilities": {
            label: round(float(proba[idx]), 4) for idx, label in enumerate(classes)
        },
        "model_name": artifact["model_name"],
    }
