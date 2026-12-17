"""Controller for Machine Learning Insights and Personalized Recommendations."""

from flask import request, jsonify

from backend.services.ml_service import MLService
from backend.services.recommendation_service import RecommendationService
from backend.utils.auth_middleware import get_current_user_id
from backend.utils.validators import validate_month


class MLController:
    """Exposes Random Forest, Linear Regression, K-Means, and Rule-Based Recommendations."""

    @staticmethod
    def predict_category():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}
        description = (data.get("description") or "").strip()
        try:
            amount = float(data.get("amount") or 0.0)
        except (TypeError, ValueError):
            amount = 0.0

        result = MLService.predict_category_for_user(user_id, description, amount)
        return jsonify({"success": True, **result}), 200

    @staticmethod
    def expense_prediction():
        user_id = get_current_user_id()
        result = MLService.get_expense_prediction_for_user(user_id, persist=True)
        return jsonify({"success": True, "prediction": result}), 200

    @staticmethod
    def spending_clusters():
        user_id = get_current_user_id()
        month = request.args.get("month")
        if month:
            month, err = validate_month(month, "Month")
            if err:
                return jsonify({"success": False, "error": err}), 400
        result = MLService.get_spending_cluster_for_user(user_id, month=month)
        return jsonify({"success": True, "clustering": result}), 200

    @staticmethod
    def full_insights():
        user_id = get_current_user_id()
        month = request.args.get("month")
        if month:
            month, err = validate_month(month, "Month")
            if err:
                return jsonify({"success": False, "error": err}), 400
        insights = MLService.get_full_ml_insights(user_id, month=month)
        recommendations = RecommendationService.generate_for_user(user_id, month=month, save_to_db=True)
        return jsonify({
            "success": True,
            **insights,
            "recommendations": recommendations,
        }), 200

    @staticmethod
    def recommendations():
        user_id = get_current_user_id()
        month = request.args.get("month")
        if month:
            month, err = validate_month(month, "Month")
            if err:
                return jsonify({"success": False, "error": err}), 400
        recs = RecommendationService.generate_for_user(user_id, month=month, save_to_db=True)
        return jsonify({"success": True, "recommendations": recs}), 200
