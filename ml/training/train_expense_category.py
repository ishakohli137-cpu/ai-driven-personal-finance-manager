"""Training script for Model 1: Random Forest Expense Categorization."""

import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.datasets.generate_dataset import generate_transactions_csv
from ml.evaluation.evaluate_classification import evaluate_classification_model
from ml.preprocessing.data_preprocessing import prepare_category_dataframe


DEFAULT_DATASET = PROJECT_ROOT / "ml" / "datasets" / "transactions.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_category_model.joblib"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "ml" / "saved_models" / "expense_category_metrics.json"


def load_training_data(dataset_path, include_user_corrections=False):
    """Load initial labeled CSV and optionally append user-corrected MySQL labels."""
    csv_path = Path(dataset_path)
    if not csv_path.exists():
        generate_transactions_csv(output_path=csv_path)

    df = pd.read_csv(csv_path)
    df["data_source"] = "initial_dataset"

    if include_user_corrections:
        try:
            from backend.models.expense_model import ExpenseModel
            corrections = ExpenseModel.list_corrected_labels()
            if corrections:
                corr_df = pd.DataFrame([
                    {
                        "description": row["description"],
                        "amount": row["amount"],
                        "category": row["corrected_category"],
                        "transaction_date": row["transaction_date"],
                        "data_source": "user_correction",
                    }
                    for row in corrections
                ])
                df = pd.concat([df, corr_df], ignore_index=True)
                print(f"Merged {len(corr_df)} user-corrected expense labels from MySQL.")
        except Exception as exc:
            print(f"Warning: Could not load user corrections from MySQL ({exc}). Using CSV only.")

    return df


def build_pipeline():
    """Construct unified TF-IDF + numerical amount preprocessing and Random Forest pipeline."""
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "desc_tfidf",
                TfidfVectorizer(ngram_range=(1, 2), max_features=1500, sublinear_tf=True),
                "clean_description",
            ),
            (
                "num_features",
                StandardScaler(),
                ["amount", "log_amount"],
            ),
        ]
    )

    classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ])


def train_and_save(
    dataset_path=DEFAULT_DATASET,
    model_path=DEFAULT_MODEL_PATH,
    metrics_path=DEFAULT_METRICS_PATH,
    include_user_corrections=False,
    sync_db=False,
):
    """Train Random Forest Classifier, evaluate metrics, and persist with Joblib."""
    raw_df = load_training_data(dataset_path, include_user_corrections=include_user_corrections)
    df = prepare_category_dataframe(raw_df)

    if len(df) < 20:
        raise ValueError("Insufficient training samples to train Random Forest classifier.")

    X = df[["clean_description", "amount", "log_amount"]]
    y = df["category"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    metrics = evaluate_classification_model(y_test, y_pred)
    metrics["train_samples"] = int(len(X_train))
    metrics["test_samples"] = int(len(X_test))
    metrics["total_samples"] = int(len(df))
    metrics["categories"] = sorted(y.unique().tolist())

    # Fit final production artifact on full dataset after holdout evaluation
    final_pipeline = build_pipeline()
    final_pipeline.fit(X, y)

    out_model = Path(model_path)
    out_model.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_pipeline, out_model)

    out_metrics = Path(metrics_path)
    out_metrics.parent.mkdir(parents=True, exist_ok=True)
    out_metrics.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    if sync_db:
        try:
            from backend.models.ml_model import MLDataModel
            MLDataModel.upsert_model_metric(
                model_name="RandomForestClassifier",
                model_type="Supervised Classification",
                metrics_dict=metrics,
                dataset_size=len(df),
                model_path=str(out_model),
            )
        except Exception as exc:
            print(f"Note: Skipped MySQL metric sync ({exc}).")

    print("=== Model 1: Random Forest Expense Classifier ===")
    print(f"Total samples : {len(df)}")
    print(f"Accuracy      : {metrics['accuracy']:.4f}")
    print(f"Precision     : {metrics['precision']:.4f}")
    print(f"Recall        : {metrics['recall']:.4f}")
    print(f"F1-Score      : {metrics['f1_score']:.4f}")
    print(f"Saved model   : {out_model}")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Random Forest Expense Classifier")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--model-out", default=str(DEFAULT_MODEL_PATH))
    parser.add_argument("--include-user-corrections", action="store_true")
    parser.add_argument("--sync-db", action="store_true")
    args = parser.parse_args()

    train_and_save(
        dataset_path=args.dataset,
        model_path=args.model_out,
        include_user_corrections=args.include_user_corrections,
        sync_db=args.sync_db,
    )
