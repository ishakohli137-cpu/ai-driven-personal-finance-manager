"""Expense and unified Transactions REST API routes."""

from flask import Blueprint

from backend.controllers.expense_controller import ExpenseController
from backend.utils.auth_middleware import login_required

expense_bp = Blueprint("expenses", __name__, url_prefix="/api")


@expense_bp.route("/expenses", methods=["GET"])
@login_required
def list_expenses():
    return ExpenseController.list_expenses()


@expense_bp.route("/expenses", methods=["POST"])
@login_required
def create_expense():
    return ExpenseController.create_expense()


@expense_bp.route("/expenses/<int:expense_id>", methods=["PUT"])
@login_required
def update_expense(expense_id):
    return ExpenseController.update_expense(expense_id)


@expense_bp.route("/expenses/<int:expense_id>", methods=["DELETE"])
@login_required
def delete_expense(expense_id):
    return ExpenseController.delete_expense(expense_id)


@expense_bp.route("/transactions", methods=["GET"])
@login_required
def list_transactions():
    return ExpenseController.list_all_transactions()
