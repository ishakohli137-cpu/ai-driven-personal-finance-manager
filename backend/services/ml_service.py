"""Service orchestrating the three core local Machine Learning models."""

from backend.config import Config
from backend.models.expense_model import ExpenseModel
from backend.models.ml_model import MLDataModel
from backend.models.user_model import UserModel
from backend.services.analytics_service import AnalyticsService
from ml.prediction.category_prediction import (
    get_category_model_metrics,
    predict_expense_category,
)
from ml.prediction.expense_prediction import (
    get_baseline_regression_metrics,
    predict_next_month_expense,
)
from ml.prediction.spending_analysis import analyze_spending_behavior


class MLService:
    """Connects Flask backend with Random Forest, Linear Regression, and K-Means modules."""

    @staticmethod
    def predict_category_for_user(user_id, description, amount=0.0):
        prefs = UserModel.get_preferences(user_id)
        threshold = float(prefs.get("low_confidence_threshold", 0.45))
        return predict_expense_category(
            description=description,
            amount=amount,
            confidence_threshold=threshold,
            model_path=Config.CATEGORY_MODEL_PATH,
        )

    @staticmethod
    def get_expense_prediction_for_user(user_id, persist=True):
        monthly_rows = ExpenseModel.monthly_totals(user_id)
        result = predict_next_month_expense(
            monthly_rows,
            min_months=3,
            model_path=Config.EXPENSE_PREDICTION_MODEL_PATH,
        )

        if persist and result.get("has_sufficient_data") and result.get("target_month"):
            metrics = result.get("user_model_metrics") or {}
            MLDataModel.save_prediction(
                user_id=user_id,
                target_month=result["target_month"],
                predicted_amount=result["predicted_amount"],
                months_used=result["months_available"],
                r2_score=metrics.get("r2_score"),
                mae_value=metrics.get("mae"),
                rmse_value=metrics.get("rmse"),
                notes=result.get("message"),
            )

        result["saved_predictions"] = MLDataModel.get_predictions(user_id)
        return result

    @staticmethod
    def get_spending_cluster_for_user(user_id, month=None):
        active_month, features = AnalyticsService.build_user_cluster_features(user_id, month=month)
        analysis = analyze_spending_behavior(features, min_transactions=3)
        analysis["analyzed_month"] = active_month
        return analysis

    @staticmethod
    def get_full_ml_insights(user_id, month=None):
        """Aggregate all three ML model outputs for the ML Insights page."""
        expenses = ExpenseModel.list_by_user(user_id, {"sort_by": "date_desc"})
        auto_categorized = [
            e for e in expenses if e.get("predicted_category") is not None
        ]
        corrected = [e for e in auto_categorized if e.get("was_corrected")]

        rf_metrics = get_category_model_metrics(Config.CATEGORY_METRICS_PATH)
        lr_baseline_metrics = get_baseline_regression_metrics(Config.EXPENSE_PREDICTION_METRICS_PATH)
        db_metrics = MLDataModel.get_all_model_metrics()

        prediction_result = MLService.get_expense_prediction_for_user(user_id, persist=True)
        cluster_result = MLService.get_spending_cluster_for_user(user_id, month=month)

        return {
            "categorization": {
                "model_name": "Random Forest Classifier",
                "model_type": "Supervised Classification (TF-IDF + Amount)",
                "total_auto_categorized": len(auto_categorized),
                "total_user_corrected": len(corrected),
                "recent_predictions": auto_categorized[:20],
                "corrected_transactions": corrected[:20],
                "metrics": rf_metrics,
            },
            "prediction": {
                "model_name": "Linear Regression",
                "model_type": "Supervised Regression",
                "forecast": prediction_result,
                "baseline_metrics": lr_baseline_metrics,
            },
            "clustering": {
                "model_name": "K-Means Clustering",
                "model_type": "Unsupervised Clustering (StandardScaler)",
                "analysis": cluster_result,
            },
            "stored_model_metrics": db_metrics,
        }
