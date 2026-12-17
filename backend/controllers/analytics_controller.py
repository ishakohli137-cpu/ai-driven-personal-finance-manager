"""Controller for Dashboard, Analytics, and Category metadata."""

from flask import request, jsonify

from backend.models.ml_model import MLDataModel
from backend.services.analytics_service import AnalyticsService
from backend.services.ml_service import MLService
from backend.services.recommendation_service import RecommendationService
from backend.utils.auth_middleware import get_current_user_id
from backend.utils.validators import validate_month


class AnalyticsController:
    """Provides dashboard metrics, deep financial analytics, and category definitions."""

    @staticmethod
    def dashboard():
        user_id = get_current_user_id()
        month = request.args.get("month")
        if month:
            month, err = validate_month(month, "Month")
            if err:
                return jsonify({"success": False, "error": err}), 400

        dash_data = AnalyticsService.get_dashboard_summary(user_id, month=month)
        prediction = MLService.get_expense_prediction_for_user(user_id, persist=True)
        clustering = MLService.get_spending_cluster_for_user(user_id, month=dash_data["active_month"])
        recommendations = RecommendationService.generate_for_user(
            user_id, month=dash_data["active_month"], save_to_db=True
        )

        dash_data["ml_insights"] = {
            "prediction": prediction,
            "clustering": clustering,
            "recommendations": recommendations,
        }
        return jsonify({"success": True, **dash_data}), 200

    @staticmethod
    def analytics():
        user_id = get_current_user_id()
        start_date = request.args.get("start_date") or None
        end_date = request.args.get("end_date") or None
        category = request.args.get("category") or None

        result = AnalyticsService.get_detailed_analytics(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            category=category,
        )
        return jsonify({"success": True, **result}), 200

    @staticmethod
    def categories():
        cat_type = request.args.get("type")
        if cat_type not in (None, "expense", "income"):
            return jsonify({"success": False, "error": "Category type must be expense or income."}), 400
        rows = MLDataModel.list_categories(cat_type=cat_type)
        return jsonify({"success": True, "categories": rows}), 200
