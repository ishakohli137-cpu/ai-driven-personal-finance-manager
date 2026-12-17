"""Runtime inference module for Model 1: Random Forest Expense Categorization."""

import json
from pathlib import Path

import joblib
import pandas as pd

from ml.preprocessing.data_preprocessing import prepare_category_dataframe

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_category_model.joblib"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_category_metrics.json"

_cached_model = None
_cached_model_path = None


def load_category_model(model_path=None):
    """Load the persisted Random Forest pipeline from disk using Joblib."""
    global _cached_model, _cached_model_path
    target = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    if not target.exists():
        raise FileNotFoundError(
            f"Expense category model not found at {target}. "
            "Run: python ml/training/train_expense_category.py"
        )
    if _cached_model is None or _cached_model_path != str(target):
        _cached_model = joblib.load(target)
        _cached_model_path = str(target)
    return _cached_model


def reload_category_model(model_path=None):
    """Clear cached model so the next inference reloads from disk."""
    global _cached_model, _cached_model_path
    _cached_model = None
    _cached_model_path = None
    return load_category_model(model_path=model_path)


def get_category_model_metrics(metrics_path=None):
    """Read saved evaluation metrics JSON for the Random Forest classifier."""
    target = Path(metrics_path) if metrics_path else DEFAULT_METRICS_PATH
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))


def predict_expense_category(description, amount=0.0, confidence_threshold=0.45, model_path=None):
    """Predict expense category, confidence score, and top alternatives."""
    if not description or not str(description).strip():
        return {
            "available": True,
            "predicted_category": "Other",
            "confidence": 0.0,
            "low_confidence": True,
            "message": "Enter a description for automatic categorization.",
            "alternatives": [],
        }

    try:
        model = load_category_model(model_path=model_path)
    except FileNotFoundError as exc:
        return {
            "available": False,
            "predicted_category": "Other",
            "confidence": 0.0,
            "low_confidence": True,
            "message": str(exc),
            "alternatives": [],
        }

    input_df = pd.DataFrame([{"description": str(description), "amount": float(amount or 0.0)}])
    prepared = prepare_category_dataframe(input_df)

    if prepared["clean_description"].iloc[0] == "":
        return {
            "available": True,
            "predicted_category": "Other",
            "confidence": 0.0,
            "low_confidence": True,
            "message": "Description contains no recognizable keywords; please choose a category manually.",
            "alternatives": [],
        }

    X = prepared[["clean_description", "amount", "log_amount"]]
    proba = model.predict_proba(X)[0]
    classes = list(model.classes_)

    ranked = sorted(zip(classes, proba), key=lambda pair: pair[1], reverse=True)
    top_category, top_prob = ranked[0]
    confidence = round(float(top_prob), 4)
    low_confidence = confidence < float(confidence_threshold)

    return {
        "available": True,
        "predicted_category": str(top_category),
        "confidence": confidence,
        "confidence_pct": round(confidence * 100, 1),
        "low_confidence": low_confidence,
        "message": (
            f"Low confidence ({round(confidence * 100, 1)}%). Please verify or select category manually."
            if low_confidence
            else f"Predicted '{top_category}' with {round(confidence * 100, 1)}% confidence."
        ),
        "alternatives": [
            {"category": str(cat), "confidence": round(float(prob), 4), "confidence_pct": round(float(prob) * 100, 1)}
            for cat, prob in ranked[:3]
        ],
    }
