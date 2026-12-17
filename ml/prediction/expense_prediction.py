"""Runtime inference module for Model 2: Linear Regression Monthly Expense Prediction."""

import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LinearRegression

from ml.evaluation.evaluate_regression import evaluate_regression_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_prediction_model.joblib"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_prediction_metrics.json"


def load_baseline_prediction_model(model_path=None):
    """Load the baseline persisted Linear Regression model using Joblib."""
    target = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    if not target.exists():
        return None
    return joblib.load(target)


def get_baseline_regression_metrics(metrics_path=None):
    """Read saved evaluation metrics JSON from offline training."""
    target = Path(metrics_path) if metrics_path else DEFAULT_METRICS_PATH
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))


def next_month_label(last_month_str):
    """Compute the YYYY-MM string immediately following last_month_str."""
    dt = datetime.strptime(last_month_str + "-01", "%Y-%m-%d")
    year = dt.year + (1 if dt.month == 12 else 0)
    month = 1 if dt.month == 12 else dt.month + 1
    return f"{year:04d}-{month:02d}"


def predict_next_month_expense(monthly_records, min_months=3, model_path=None):
    """Predict next month's expenses strictly from user's historical monthly MySQL totals.

    Args:
        monthly_records: list of dicts [{"month": "YYYY-MM", "total_expenses": float}, ...]
                         sorted chronologically.
        min_months: minimum historical months required before issuing a forecast.
    """
    baseline_model = load_baseline_prediction_model(model_path=model_path)
    baseline_metrics = get_baseline_regression_metrics()

    if not monthly_records or len(monthly_records) < min_months:
        count = len(monthly_records) if monthly_records else 0
        return {
            "has_sufficient_data": False,
            "months_available": count,
            "months_required": min_months,
            "is_estimate": True,
            "predicted_amount": None,
            "target_month": None,
            "historical": monthly_records or [],
            "comparison": [],
            "user_model_metrics": None,
            "baseline_model_metrics": baseline_metrics,
            "baseline_model_loaded": baseline_model is not None,
            "message": (
                f"Insufficient historical data for reliable expense forecasting. "
                f"At least {min_months} months of expense records are required "
                f"(currently {count} month(s) recorded)."
            ),
        }

    ordered = sorted(monthly_records, key=lambda r: r["month"])
    months = [r["month"] for r in ordered]
    y = np.array([float(r["total_expenses"]) for r in ordered], dtype=float)
    X = np.arange(len(ordered), dtype=float).reshape(-1, 1)

    # Fit Linear Regression on the user's actual historical monthly series
    user_lr = LinearRegression()
    user_lr.fit(X, y)

    fitted = np.maximum(user_lr.predict(X), 0.0)
    next_idx = np.array([[float(len(ordered))]])
    predicted_next = max(float(user_lr.predict(next_idx)[0]), 0.0)
    predicted_next = round(predicted_next, 2)

    user_metrics = evaluate_regression_model(y, fitted)
    user_metrics["slope_per_month"] = round(float(user_lr.coef_[0]), 2)
    user_metrics["intercept"] = round(float(user_lr.intercept_), 2)

    # Walk-forward test evaluation when >= 4 months exist
    if len(ordered) >= 4:
        split = len(ordered) - 1
        wf_lr = LinearRegression()
        wf_lr.fit(X[:split], y[:split])
        wf_pred = max(float(wf_lr.predict(X[split:])[0]), 0.0)
        user_metrics["last_month_backtest"] = {
            "month": months[-1],
            "actual": round(float(y[-1]), 2),
            "predicted": round(wf_pred, 2),
            "error": round(float(y[-1]) - wf_pred, 2),
        }

    comparison = [
        {
            "month": months[i],
            "actual_amount": round(float(y[i]), 2),
            "fitted_amount": round(float(fitted[i]), 2),
        }
        for i in range(len(months))
    ]

    target_month = next_month_label(months[-1])
    trend_direction = (
        "increasing" if user_lr.coef_[0] > 50 else ("decreasing" if user_lr.coef_[0] < -50 else "stable")
    )

    return {
        "has_sufficient_data": True,
        "months_available": len(ordered),
        "months_required": min_months,
        "is_estimate": True,
        "target_month": target_month,
        "predicted_amount": predicted_next,
        "trend_direction": trend_direction,
        "historical": ordered,
        "comparison": comparison,
        "user_model_metrics": user_metrics,
        "baseline_model_metrics": baseline_metrics,
        "baseline_model_loaded": baseline_model is not None,
        "message": (
            f"Estimated {target_month} expenses: {predicted_next:,.2f} based on "
            f"{len(ordered)} months of your historical spending (Linear Regression estimate)."
        ),
    }
