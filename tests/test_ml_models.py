"""Unit and integration tests for the three core ML models (Random Forest, Linear Regression, K-Means)."""

import tempfile
from pathlib import Path

from ml.datasets.generate_dataset import generate_monthly_profiles_csv, generate_transactions_csv
from ml.prediction.category_prediction import predict_expense_category, reload_category_model
from ml.prediction.expense_prediction import predict_next_month_expense
from ml.prediction.spending_analysis import analyze_spending_behavior
from ml.training.train_expense_category import train_and_save as train_rf
from ml.training.train_expense_prediction import train_and_save as train_lr
from ml.training.train_spending_clusters import train_and_save as train_km


def test_random_forest_training_and_prediction(tmp_path):
    csv_path = tmp_path / "transactions.csv"
    model_path = tmp_path / "rf.joblib"
    metrics_path = tmp_path / "rf_metrics.json"

    generate_transactions_csv(output_path=csv_path, num_months=6)
    metrics = train_rf(
        dataset_path=csv_path,
        model_path=model_path,
        metrics_path=metrics_path,
    )
    assert model_path.exists()
    assert metrics["accuracy"] >= 0.70

    reload_category_model(model_path=model_path)
    pred = predict_expense_category("Swiggy dinner food order", 450, model_path=model_path)
    assert pred["predicted_category"] == "Food"
    assert 0.0 <= pred["confidence"] <= 1.0


def test_linear_regression_sufficient_and_insufficient_data(tmp_path):
    csv_path = tmp_path / "transactions.csv"
    model_path = tmp_path / "lr.joblib"
    metrics_path = tmp_path / "lr_metrics.json"

    generate_transactions_csv(output_path=csv_path, num_months=8)
    metrics = train_lr(dataset_path=csv_path, model_path=model_path, metrics_path=metrics_path)
    assert model_path.exists()
    assert "mae" in metrics and "rmse" in metrics and "r2_score" in metrics

    # Insufficient data guard (< 3 months)
    short_result = predict_next_month_expense(
        [{"month": "2026-01", "total_expenses": 15000.0}],
        min_months=3,
        model_path=model_path,
    )
    assert short_result["has_sufficient_data"] is False
    assert short_result["predicted_amount"] is None

    # Valid sequential trend forecast
    history = [
        {"month": "2026-01", "total_expenses": 15000.0},
        {"month": "2026-02", "total_expenses": 16000.0},
        {"month": "2026-03", "total_expenses": 17000.0},
        {"month": "2026-04", "total_expenses": 18000.0},
    ]
    forecast = predict_next_month_expense(history, min_months=3, model_path=model_path)
    assert forecast["has_sufficient_data"] is True
    assert forecast["is_estimate"] is True
    assert forecast["target_month"] == "2026-05"
    assert abs(forecast["predicted_amount"] - 19000.0) < 10.0


def test_kmeans_clustering_training_and_analysis(tmp_path):
    csv_path = tmp_path / "profiles.csv"
    model_path = tmp_path / "km.joblib"
    scaler_path = tmp_path / "scaler.joblib"
    meta_path = tmp_path / "meta.json"

    generate_monthly_profiles_csv(output_path=csv_path, num_profiles=90)
    meta = train_km(
        dataset_path=csv_path,
        model_path=model_path,
        scaler_path=scaler_path,
        meta_path=meta_path,
    )
    assert model_path.exists() and scaler_path.exists() and meta_path.exists()
    assert meta["n_clusters"] >= 2

    # Insufficient activity guard
    low_tx = analyze_spending_behavior({"monthly_income": 0, "monthly_expenses": 0, "transaction_frequency": 1})
    assert low_tx["has_sufficient_data"] is False
