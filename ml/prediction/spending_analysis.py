"""Runtime inference module for Model 3: K-Means Spending Behavior Analysis."""

import json
from pathlib import Path

import joblib
import pandas as pd

from ml.preprocessing.data_preprocessing import CLUSTER_FEATURE_COLUMNS

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_model.joblib"
DEFAULT_SCALER_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_scaler.joblib"
DEFAULT_META_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_metadata.json"

_cached_cluster_artifacts = None


def load_cluster_artifacts(model_path=None, scaler_path=None, meta_path=None):
    """Load persisted K-Means model, StandardScaler, and centroid metadata."""
    global _cached_cluster_artifacts
    m_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    s_path = Path(scaler_path) if scaler_path else DEFAULT_SCALER_PATH
    meta_file = Path(meta_path) if meta_path else DEFAULT_META_PATH

    if not (m_path.exists() and s_path.exists() and meta_file.exists()):
        raise FileNotFoundError(
            "K-Means clustering artifacts not found. Run: python ml/training/train_spending_clusters.py"
        )

    if _cached_cluster_artifacts is None:
        kmeans = joblib.load(m_path)
        scaler = joblib.load(s_path)
        metadata = json.loads(meta_file.read_text(encoding="utf-8"))
        _cached_cluster_artifacts = (kmeans, scaler, metadata)

    return _cached_cluster_artifacts


def analyze_spending_behavior(user_features, min_transactions=3):
    """Assign user's monthly financial metrics to a K-Means spending profile cluster."""
    tx_count = int(user_features.get("transaction_frequency", 0) or 0)
    monthly_expenses = float(user_features.get("monthly_expenses", 0.0) or 0.0)
    monthly_income = float(user_features.get("monthly_income", 0.0) or 0.0)

    if tx_count < min_transactions or (monthly_expenses <= 0 and monthly_income <= 0):
        return {
            "has_sufficient_data": False,
            "available": True,
            "cluster_id": None,
            "profile_label": None,
            "profile_description": None,
            "user_features": user_features,
            "cluster_averages": None,
            "all_clusters": [],
            "message": (
                f"Insufficient transaction activity to determine your spending profile. "
                f"Record at least {min_transactions} expense transactions in the selected period "
                f"(currently {tx_count})."
            ),
        }

    try:
        kmeans, scaler, metadata = load_cluster_artifacts()
    except FileNotFoundError as exc:
        return {
            "has_sufficient_data": False,
            "available": False,
            "cluster_id": None,
            "profile_label": None,
            "message": str(exc),
        }

    ordered_row = {col: float(user_features.get(col, 0.0) or 0.0) for col in CLUSTER_FEATURE_COLUMNS}
    input_df = pd.DataFrame([ordered_row], columns=CLUSTER_FEATURE_COLUMNS)
    scaled_X = scaler.transform(input_df)
    cluster_id = int(kmeans.predict(scaled_X)[0])

    cluster_info = metadata["clusters"].get(str(cluster_id), {})
    centroid = cluster_info.get("centroid", {})

    comparisons = []
    for col in CLUSTER_FEATURE_COLUMNS:
        u_val = round(ordered_row[col], 2)
        c_val = round(float(centroid.get(col, 0.0)), 2)
        diff = round(u_val - c_val, 2)
        comparisons.append({
            "feature": col,
            "label": col.replace("_", " ").title(),
            "user_value": u_val,
            "cluster_average": c_val,
            "difference": diff,
        })

    return {
        "has_sufficient_data": True,
        "available": True,
        "cluster_id": cluster_id,
        "profile_label": cluster_info.get("label", f"Cluster {cluster_id}"),
        "profile_description": cluster_info.get("description", ""),
        "silhouette_score": metadata.get("silhouette_score"),
        "n_clusters": metadata.get("n_clusters"),
        "elbow_evaluation": metadata.get("elbow_evaluation", []),
        "user_features": ordered_row,
        "cluster_averages": centroid,
        "comparisons": comparisons,
        "all_clusters": list(metadata["clusters"].values()),
        "message": (
            f"Your spending behavior matches the '{cluster_info.get('label', f'Cluster {cluster_id}')}' "
            f"profile based on your monthly income, expenditure, savings rate, and transaction frequency."
        ),
    }
