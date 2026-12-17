"""Training script for Model 2: Linear Regression Monthly Expense Prediction."""

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.datasets.generate_dataset import generate_transactions_csv
from ml.evaluation.evaluate_regression import evaluate_regression_model
from ml.preprocessing.data_preprocessing import aggregate_monthly_expenses


DEFAULT_DATASET = PROJECT_ROOT / "ml" / "datasets" / "transactions.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_prediction_model.joblib"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_prediction_metrics.json"


def train_and_save(
    dataset_path=DEFAULT_DATASET,
    model_path=DEFAULT_MODEL_PATH,
    metrics_path=DEFAULT_METRICS_PATH,
    sync_db=False,
):
    """Aggregate monthly expenses, train Linear Regression, evaluate, and save via Joblib."""
    csv_path = Path(dataset_path)
    if not csv_path.exists():
        generate_transactions_csv(output_path=csv_path)

    raw_df = pd.read_csv(csv_path)
    monthly_df = aggregate_monthly_expenses(raw_df)

    if len(monthly_df) < 3:
        raise ValueError("At least 3 months of aggregated expenses are required to train Linear Regression.")

    X = monthly_df[["month_index"]].values
    y = monthly_df["total_expenses"].values

    # Hold out last 2 months (or 1 if <=4 months) for realistic regression evaluation
    test_size = 2 if len(monthly_df) >= 6 else 1
    X_train, X_test = X[:-test_size], X[-test_size:]
    y_train, y_test = y[:-test_size], y[-test_size:]

    eval_model = LinearRegression()
    eval_model.fit(X_train, y_train)
    y_test_pred = np.maximum(eval_model.predict(X_test), 0.0)
    holdout_metrics = evaluate_regression_model(y_test, y_test_pred)

    # Fit production baseline model on all monthly aggregates
    full_model = LinearRegression()
    full_model.fit(X, y)
    y_full_pred = np.maximum(full_model.predict(X), 0.0)
    in_sample_metrics = evaluate_regression_model(y, y_full_pred)

    metrics = {
        "months_count": int(len(monthly_df)),
        "slope_per_month": round(float(full_model.coef_[0]), 2),
        "intercept": round(float(full_model.intercept_), 2),
        "holdout": holdout_metrics,
        "in_sample": in_sample_metrics,
        "mae": holdout_metrics["mae"],
        "mse": holdout_metrics["mse"],
        "rmse": holdout_metrics["rmse"],
        "r2_score": in_sample_metrics["r2_score"],
    }

    out_model = Path(model_path)
    out_model.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(full_model, out_model)

    out_metrics = Path(metrics_path)
    out_metrics.parent.mkdir(parents=True, exist_ok=True)
    out_metrics.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    if sync_db:
        try:
            from backend.models.ml_model import MLDataModel
            MLDataModel.upsert_model_metric(
                model_name="LinearRegression",
                model_type="Supervised Regression",
                metrics_dict=metrics,
                dataset_size=len(monthly_df),
                model_path=str(out_model),
            )
        except Exception as exc:
            print(f"Note: Skipped MySQL metric sync ({exc}).")

    print("=== Model 2: Linear Regression Expense Forecaster ===")
    print(f"Months aggregated : {len(monthly_df)}")
    print(f"Holdout MAE       : {holdout_metrics['mae']:.2f}")
    print(f"Holdout RMSE      : {holdout_metrics['rmse']:.2f}")
    print(f"Trend R^2         : {in_sample_metrics['r2_score']:.4f}")
    print(f"Saved model       : {out_model}")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Linear Regression Expense Forecaster")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--model-out", default=str(DEFAULT_MODEL_PATH))
    parser.add_argument("--sync-db", action="store_true")
    args = parser.parse_args()

    train_and_save(
        dataset_path=args.dataset,
        model_path=args.model_out,
        sync_db=args.sync_db,
    )
