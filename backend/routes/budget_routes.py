"""Budget REST API routes."""

from flask import Blueprint

from backend.controllers.budget_controller import BudgetController
from backend.utils.auth_middleware import login_required

budget_bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")


@budget_bp.route("", methods=["GET"])
@login_required
def list_budgets():
    return BudgetController.list_budgets()


@budget_bp.route("", methods=["POST"])
@login_required
def create_budget():
    return BudgetController.create_or_upsert_budget()


@budget_bp.route("/<int:budget_id>", methods=["PUT"])
@login_required
def update_budget(budget_id):
    return BudgetController.update_budget(budget_id)


@budget_bp.route("/<int:budget_id>", methods=["DELETE"])
@login_required
def delete_budget(budget_id):
    return BudgetController.delete_budget(budget_id)
