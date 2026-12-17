"""Application configuration loaded from environment variables."""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central Flask, MySQL, Session, and ML model configuration."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-change-this-secret-key-in-production")
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
    API_HOST = os.getenv("API_HOST", "127.0.0.1")
    API_PORT = int(os.getenv("API_PORT", "5000"))

    # CORS settings (supports local file/live-server/same-origin frontend)
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:5500")
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            f"{FRONTEND_ORIGIN},http://localhost:5500,http://127.0.0.1:5000,http://localhost:5000,http://127.0.0.1:8000,http://localhost:8000",
        ).split(",")
        if origin.strip()
    ]

    # MySQL configuration
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ai_finance_manager")

    # Session configuration
    SESSION_COOKIE_NAME = "ai_finance_session"
    SESSION_COOKIE_HTTPONLY = os.getenv("SESSION_COOKIE_HTTPONLY", "True").lower() == "true"
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # Local ML Model Paths (Joblib)
    CATEGORY_MODEL_PATH = str(
        BASE_DIR / os.getenv("CATEGORY_MODEL_PATH", "ml/saved_models/expense_category_model.joblib")
    )
    CATEGORY_METRICS_PATH = str(
        BASE_DIR / "ml/saved_models/expense_category_metrics.json"
    )
    EXPENSE_PREDICTION_MODEL_PATH = str(
        BASE_DIR / os.getenv("EXPENSE_PREDICTION_MODEL_PATH", "ml/saved_models/expense_prediction_model.joblib")
    )
    EXPENSE_PREDICTION_METRICS_PATH = str(
        BASE_DIR / "ml/saved_models/expense_prediction_metrics.json"
    )
    SPENDING_CLUSTER_MODEL_PATH = str(
        BASE_DIR / os.getenv("SPENDING_CLUSTER_MODEL_PATH", "ml/saved_models/spending_cluster_model.joblib")
    )
    SPENDING_SCALER_PATH = str(
        BASE_DIR / os.getenv("SPENDING_SCALER_PATH", "ml/saved_models/spending_cluster_scaler.joblib")
    )
    SPENDING_CLUSTER_META_PATH = str(
        BASE_DIR / "ml/saved_models/spending_cluster_metadata.json"
    )

    # Supported domain constants
    EXPENSE_CATEGORIES = [
        "Food",
        "Transport",
        "Shopping",
        "Entertainment",
        "Bills",
        "Education",
        "Healthcare",
        "Rent",
        "Travel",
        "Other",
    ]
    INCOME_SOURCES = [
        "Salary",
        "Freelancing",
        "Business",
        "Scholarship",
        "Investments",
        "Other",
    ]
    PAYMENT_METHODS = [
        "UPI",
        "Credit Card",
        "Debit Card",
        "Cash",
        "Net Banking",
        "Wallet",
        "Other",
    ]
