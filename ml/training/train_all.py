"""Convenience script to generate datasets and train all three core ML models."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.datasets.generate_dataset import generate_transactions_csv, generate_monthly_profiles_csv
from ml.training.train_expense_category import train_and_save as train_category_model
from ml.training.train_expense_prediction import train_and_save as train_prediction_model
from ml.training.train_spending_clusters import train_and_save as train_cluster_model


def main(sync_db=False):
    generate_transactions_csv()
    generate_monthly_profiles_csv()
    cat_metrics = train_category_model(sync_db=sync_db)
    pred_metrics = train_prediction_model(sync_db=sync_db)
    cluster_meta = train_cluster_model(sync_db=sync_db)
    return {
        "random_forest": cat_metrics,
        "linear_regression": pred_metrics,
        "kmeans": cluster_meta,
    }


if __name__ == "__main__":
    sync = "--sync-db" in sys.argv
    main(sync_db=sync)
