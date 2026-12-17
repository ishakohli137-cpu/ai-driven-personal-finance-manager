"""Evaluation utilities for Model 1 (Random Forest Expense Classification)."""

from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report


def evaluate_classification_model(y_true, y_pred):
    """Compute accuracy, precision, recall, F1-score, and per-class breakdown."""
    accuracy = float(accuracy_score(y_true, y_pred))
    precision = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    recall = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    report = classification_report(y_true, y_pred, output_dict=True, zero_division=0)

    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "per_class": {
            label: {
                "precision": round(float(vals["precision"]), 4),
                "recall": round(float(vals["recall"]), 4),
                "f1_score": round(float(vals["f1-score"]), 4),
                "support": int(vals["support"]),
            }
            for label, vals in report.items()
            if isinstance(vals, dict) and "precision" in vals
            and label not in ("macro avg", "weighted avg")
        },
    }
