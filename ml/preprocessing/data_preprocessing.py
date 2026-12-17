"""Data cleaning and feature engineering utilities shared across training and prediction."""

import re
import numpy as np
import pandas as pd


CLUSTER_FEATURE_COLUMNS = [
    "monthly_income",
    "monthly_expenses",
    "avg_transaction_amount",
    "food_expenditure",
    "shopping_expenditure",
    "entertainment_expenditure",
    "savings_amount",
    "savings_percentage",
    "transaction_frequency",
]


def clean_description(text):
    """Normalize transaction descriptions for TF-IDF feature extraction."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    cleaned = str(text).lower().strip()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    cleaned = re.sub(r"\b\d+\b", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def prepare_category_dataframe(df):
    """Validate and prepare DataFrame for Random Forest expense categorization."""
    required = {"description", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns for categorization: {sorted(missing)}")

    prepared = df.copy()
    prepared["clean_description"] = prepared["description"].apply(clean_description)
    prepared["amount"] = pd.to_numeric(prepared["amount"], errors="coerce").fillna(0.0).clip(lower=0.0)
    prepared["log_amount"] = np.log1p(prepared["amount"])

    if "category" in prepared.columns:
        prepared["category"] = prepared["category"].astype(str).str.strip()
        prepared = prepared[prepared["clean_description"] != ""].copy()

    return prepared


def aggregate_monthly_expenses(df):
    """Aggregate raw transaction DataFrame into chronological monthly expense totals."""
    if df.empty:
        return pd.DataFrame(columns=["month", "month_index", "total_expenses", "transaction_count"])

    work = df.copy()
    work["transaction_date"] = pd.to_datetime(work["transaction_date"], errors="coerce")
    work["amount"] = pd.to_numeric(work["amount"], errors="coerce").fillna(0.0)
    work = work.dropna(subset=["transaction_date"])

    work["month"] = work["transaction_date"].dt.to_period("M").astype(str)
    monthly = (
        work.groupby("month", as_index=False)
        .agg(total_expenses=("amount", "sum"), transaction_count=("amount", "count"))
        .sort_values("month")
        .reset_index(drop=True)
    )
    monthly["month_index"] = np.arange(len(monthly), dtype=float)
    monthly["total_expenses"] = monthly["total_expenses"].round(2)
    return monthly


def prepare_cluster_dataframe(df):
    """Clean and impute missing values for K-Means spending behavior features."""
    prepared = df.copy()
    for col in CLUSTER_FEATURE_COLUMNS:
        if col not in prepared.columns:
            prepared[col] = 0.0
        prepared[col] = pd.to_numeric(prepared[col], errors="coerce")
        median_val = prepared[col].median()
        fill_val = 0.0 if np.isnan(median_val) else float(median_val)
        prepared[col] = prepared[col].fillna(fill_val)
    return prepared[CLUSTER_FEATURE_COLUMNS]
