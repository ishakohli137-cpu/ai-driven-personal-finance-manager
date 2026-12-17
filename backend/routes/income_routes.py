"""Income REST API routes."""

from flask import Blueprint

from backend.controllers.income_controller import IncomeController
from backend.utils.auth_middleware import login_required

income_bp = Blueprint("income", __name__, url_prefix="/api/income")


@income_bp.route("", methods=["GET"])
@login_required
def list_income():
    return IncomeController.list_income()


@income_bp.route("", methods=["POST"])
@login_required
def create_income():
    return IncomeController.create_income()


@income_bp.route("/<int:income_id>", methods=["PUT"])
@login_required
def update_income(income_id):
    return IncomeController.update_income(income_id)


@income_bp.route("/<int:income_id>", methods=["DELETE"])
@login_required
def delete_income(income_id):
    return IncomeController.delete_income(income_id)
