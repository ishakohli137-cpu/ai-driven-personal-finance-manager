"""Controller for Budget CRUD, utilization tracking, and threshold alerts (75%, 90%, 100%)."""

from flask import request, jsonify

from backend.config import Config
from backend.models.budget_model import BudgetModel
from backend.models.user_model import UserModel
from backend.utils.auth_middleware import get_current_user_id
from backend.utils.validators import (
    current_month_str,
    validate_choice,
    validate_month,
    validate_positive_decimal,
    validate_text,
)


class BudgetController:
    """Handles monthly and category-wise budget creation, updates, deletion, and alerts."""

    @staticmethod
    def list_budgets():
        user_id = get_current_user_id()
        month = request.args.get("month")
        if month == "all":
            month = None
        elif month:
            month, err = validate_month(month, "Budget month")
            if err:
                return jsonify({"success": False, "error": err}), 400
        else:
            month = current_month_str()

        budgets = BudgetModel.list_with_utilization(user_id, budget_month=month)
        all_history = BudgetModel.list_with_utilization(user_id, budget_month=None)
        prefs = UserModel.get_preferences(user_id)

        alerts = []
        for b in budgets:
            util = b["utilization_pct"]
            if util >= 100 and prefs.get("budget_alert_100", True):
                alerts.append({
                    "budget_id": b["budget_id"],
                    "category": b["category"],
                    "level": "100%",
                    "severity": "alert",
                    "message": f"{b['category']} budget reached {util:.0f}% ({b['amount_spent']:.0f} / {b['amount_limit']:.0f}).",
                })
            elif util >= 90 and prefs.get("budget_alert_90", True):
                alerts.append({
                    "budget_id": b["budget_id"],
                    "category": b["category"],
                    "level": "90%",
                    "severity": "alert",
                    "message": f"{b['category']} budget is at {util:.0f}% utilization.",
                })
            elif util >= 75 and prefs.get("budget_alert_75", True):
                alerts.append({
                    "budget_id": b["budget_id"],
                    "category": b["category"],
                    "level": "75%",
                    "severity": "warning",
                    "message": f"{b['category']} budget has passed 75% ({util:.0f}% used).",
                })

        return jsonify({
            "success": True,
            "month": month or "all",
            "budgets": budgets,
            "history": all_history,
            "alerts": alerts,
        }), 200

    @staticmethod
    def create_or_upsert_budget():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        allowed_categories = ["Overall"] + Config.EXPENSE_CATEGORIES
        category, err = validate_choice(data.get("category", "Overall"), allowed_categories, "Budget category")
        if err:
            return jsonify({"success": False, "error": err}), 400

        budget_month, err = validate_month(data.get("budget_month", current_month_str()), "Budget month")
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount_limit, err = validate_positive_decimal(data.get("amount_limit"), "Budget limit")
        if err:
            return jsonify({"success": False, "error": err}), 400

        notes, err = validate_text(data.get("notes"), "Notes", required=False, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        budget_id = BudgetModel.upsert(
            user_id=user_id,
            category=category,
            budget_month=budget_month,
            amount_limit=amount_limit,
            notes=notes or None,
        )
        budgets = BudgetModel.list_with_utilization(user_id, budget_month=budget_month)
        created = next((b for b in budgets if b["budget_id"] == budget_id), None)
        return jsonify({"success": True, "message": "Budget saved successfully.", "budget": created}), 201

    @staticmethod
    def update_budget(budget_id):
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        allowed_categories = ["Overall"] + Config.EXPENSE_CATEGORIES
        category, err = validate_choice(data.get("category"), allowed_categories, "Budget category")
        if err:
            return jsonify({"success": False, "error": err}), 400

        budget_month, err = validate_month(data.get("budget_month"), "Budget month")
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount_limit, err = validate_positive_decimal(data.get("amount_limit"), "Budget limit")
        if err:
            return jsonify({"success": False, "error": err}), 400

        notes, err = validate_text(data.get("notes"), "Notes", required=False, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        ok = BudgetModel.update(
            user_id=user_id,
            budget_id=budget_id,
            category=category,
            budget_month=budget_month,
            amount_limit=amount_limit,
            notes=notes or None,
        )
        if not ok:
            return jsonify({"success": False, "error": "Budget record not found."}), 404

        budgets = BudgetModel.list_with_utilization(user_id, budget_month=budget_month)
        updated = next((b for b in budgets if b["budget_id"] == budget_id), None)
        return jsonify({"success": True, "message": "Budget updated successfully.", "budget": updated}), 200

    @staticmethod
    def delete_budget(budget_id):
        user_id = get_current_user_id()
        deleted = BudgetModel.delete(user_id, budget_id)
        if not deleted:
            return jsonify({"success": False, "error": "Budget record not found."}), 404
        return jsonify({"success": True, "message": "Budget deleted successfully."}), 200
