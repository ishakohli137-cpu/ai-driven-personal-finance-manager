"""Training script for Model 3: K-Means Spending Behavior Clustering."""

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.datasets.generate_dataset import generate_monthly_profiles_csv
from ml.preprocessing.data_preprocessing import CLUSTER_FEATURE_COLUMNS, prepare_cluster_dataframe


DEFAULT_DATASET = PROJECT_ROOT / "ml" / "datasets" / "monthly_profiles.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_model.joblib"
DEFAULT_SCALER_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_scaler.joblib"
DEFAULT_META_PATH = PROJECT_ROOT / "ml" / "saved_models" / "spending_cluster_metadata.json"


def assign_data_driven_labels(cluster_profiles):
    """Label clusters strictly by observed average spending and savings characteristics.

    Never assumes cluster 0 == Low Spending. Sorts clusters by average monthly
    expenses ascending (and savings percentage descending as tie-breaker).
    """
    sorted_clusters = sorted(
        cluster_profiles,
        key=lambda item: (item["centroid"]["monthly_expenses"], -item["centroid"]["savings_percentage"]),
    )
    k = len(sorted_clusters)
    if k == 2:
        names = ["Low Spending Profile", "High Spending Profile"]
    elif k == 3:
        names = ["Low Spending Profile", "Moderate Spending Profile", "High Spending Profile"]
    elif k == 4:
        names = [
            "Conservative Saver Profile",
            "Low Spending Profile",
            "Moderate Spending Profile",
            "High Spending Profile",
        ]
    else:
        names = [f"Spending Tier {idx + 1}" for idx in range(k)]

    descriptions = {
        "Conservative Saver Profile": "Very disciplined spending with strong monthly surplus and high savings ratio.",
        "Low Spending Profile": "Controlled monthly expenditure with healthy savings and modest discretionary outflow.",
        "Moderate Spending Profile": "Balanced expenditure across essentials and lifestyle with steady savings.",
        "High Spending Profile": "Elevated discretionary spending (shopping/entertainment) and tighter savings margin.",
    }

    labeled = {}
    for idx, profile in enumerate(sorted_clusters):
        label_name = names[idx]
        profile["label"] = label_name
        profile["description"] = descriptions.get(
            label_name,
            f"Average monthly expenses of {profile['centroid']['monthly_expenses']:.0f} and savings rate of {profile['centroid']['savings_percentage']:.1f}%.",
        )
        labeled[str(profile["cluster_id"])] = profile
    return labeled


def train_and_save(
    dataset_path=DEFAULT_DATASET,
    model_path=DEFAULT_MODEL_PATH,
    scaler_path=DEFAULT_SCALER_PATH,
    meta_path=DEFAULT_META_PATH,
    sync_db=False,
):
    """Standardize features, evaluate Elbow & Silhouette scores, fit K-Means, and persist."""
    csv_path = Path(dataset_path)
    if not csv_path.exists():
        generate_monthly_profiles_csv(output_path=csv_path)

    raw_df = pd.read_csv(csv_path)
    features_df = prepare_cluster_dataframe(raw_df)

    if len(features_df) < 10:
        raise ValueError("Need at least 10 monthly behavioral profiles to train K-Means clustering.")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(features_df)

    elbow_results = []
    best_k = 3
    best_silhouette = -1.0

    max_k = min(6, len(features_df) - 1)
    for k in range(2, max_k + 1):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels))
        inertia = float(km.inertia_)
        elbow_results.append({
            "k": k,
            "inertia": round(inertia, 2),
            "silhouette_score": round(sil, 4),
        })
        if sil > best_silhouette:
            best_silhouette = sil
            best_k = k

    # Fit final K-Means with the optimal k selected by Silhouette evaluation
    final_kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    cluster_ids = final_kmeans.fit_predict(X_scaled)
    final_silhouette = float(silhouette_score(X_scaled, cluster_ids))

    # Compute actual unscaled centroids for transparent interpretation
    features_with_cluster = features_df.copy()
    features_with_cluster["cluster_id"] = cluster_ids

    raw_profiles = []
    for cid in range(best_k):
        subset = features_with_cluster[features_with_cluster["cluster_id"] == cid]
        centroid_dict = {
            col: round(float(subset[col].mean()), 2) for col in CLUSTER_FEATURE_COLUMNS
        }
        raw_profiles.append({
            "cluster_id": int(cid),
            "member_count": int(len(subset)),
            "centroid": centroid_dict,
        })

    cluster_map = assign_data_driven_labels(raw_profiles)

    metadata = {
        "n_clusters": int(best_k),
        "silhouette_score": round(final_silhouette, 4),
        "elbow_evaluation": elbow_results,
        "feature_columns": CLUSTER_FEATURE_COLUMNS,
        "clusters": cluster_map,
        "dataset_size": int(len(features_df)),
    }

    out_model = Path(model_path)
    out_model.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_kmeans, out_model)

    out_scaler = Path(scaler_path)
    joblib.dump(scaler, out_scaler)

    out_meta = Path(meta_path)
    out_meta.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    if sync_db:
        try:
            from backend.models.ml_model import MLDataModel
            MLDataModel.upsert_model_metric(
                model_name="KMeans",
                model_type="Unsupervised Clustering",
                metrics_dict={
                    "n_clusters": best_k,
                    "silhouette_score": round(final_silhouette, 4),
                    "elbow_evaluation": elbow_results,
                },
                dataset_size=len(features_df),
                model_path=str(out_model),
            )
        except Exception as exc:
            print(f"Note: Skipped MySQL metric sync ({exc}).")

    print("=== Model 3: K-Means Spending Behavior Clustering ===")
    print(f"Profiles analyzed : {len(features_df)}")
    print(f"Optimal K         : {best_k}")
    print(f"Silhouette Score  : {final_silhouette:.4f}")
    for cid, info in cluster_map.items():
        print(
            f"  Cluster {cid} -> {info['label']} "
            f"(avg expense: {info['centroid']['monthly_expenses']:.0f}, "
            f"savings %: {info['centroid']['savings_percentage']:.1f}%)"
        )
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train K-Means Spending Behavior Model")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--model-out", default=str(DEFAULT_MODEL_PATH))
    parser.add_argument("--scaler-out", default=str(DEFAULT_SCALER_PATH))
    parser.add_argument("--sync-db", action="store_true")
    args = parser.parse_args()

    train_and_save(
        dataset_path=args.dataset,
        model_path=args.model_out,
        scaler_path=args.scaler_out,
        sync_db=args.sync_db,
    )
