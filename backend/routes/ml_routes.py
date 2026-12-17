"""Machine Learning Insights & Recommendation REST API routes."""

from flask import Blueprint

from backend.controllers.ml_controller import MLController
from backend.utils.auth_middleware import login_required

ml_bp = Blueprint("ml", __name__, url_prefix="/api")


@ml_bp.route("/ml/predict-category", methods=["POST"])
@login_required
def predict_category():
    return MLController.predict_category()


@ml_bp.route("/ml/expense-prediction", methods=["GET"])
@login_required
def expense_prediction():
    return MLController.expense_prediction()


@ml_bp.route("/ml/spending-clusters", methods=["GET"])
@login_required
def spending_clusters():
    return MLController.spending_clusters()


@ml_bp.route("/ml/insights", methods=["GET"])
@login_required
def full_insights():
    return MLController.full_insights()


@ml_bp.route("/recommendations", methods=["GET"])
@login_required
def recommendations():
    return MLController.recommendations()
