"""Dashboard, Analytics, and Categories REST API routes."""

from flask import Blueprint

from backend.controllers.analytics_controller import AnalyticsController
from backend.utils.auth_middleware import login_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")


@analytics_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    return AnalyticsController.dashboard()


@analytics_bp.route("/analytics", methods=["GET"])
@login_required
def analytics():
    return AnalyticsController.analytics()


@analytics_bp.route("/categories", methods=["GET"])
@login_required
def categories():
    return AnalyticsController.categories()
