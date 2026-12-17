"""Controller for Expense CRUD, unified transactions, and Random Forest auto-categorization."""

from flask import request, jsonify

from backend.config import Config
from backend.models.expense_model import ExpenseModel
from backend.models.income_model import IncomeModel
from backend.services.ml_service import MLService
from backend.utils.auth_middleware import get_current_user_id
from backend.utils.validators import (
    validate_choice,
    validate_date,
    validate_positive_decimal,
    validate_text,
)


def _parse_optional_decimal(raw_val, label):
    if raw_val is None or raw_val == "":
        return None, None
    return validate_positive_decimal(raw_val, label, allow_zero=True)


class ExpenseController:
    """Handles expense management and ML-assisted categorization."""

    @staticmethod
    def list_expenses():
        user_id = get_current_user_id()
        min_amt, err = _parse_optional_decimal(request.args.get("min_amount"), "Minimum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400
        max_amt, err = _parse_optional_decimal(request.args.get("max_amount"), "Maximum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        category = request.args.get("category")
        if category and category != "All":
            _, err = validate_choice(category, Config.EXPENSE_CATEGORIES, "Category")
            if err:
                return jsonify({"success": False, "error": err}), 400
        else:
            category = None

        payment_method = request.args.get("payment_method")
        if payment_method and payment_method != "All":
            _, err = validate_choice(payment_method, Config.PAYMENT_METHODS, "Payment method")
            if err:
                return jsonify({"success": False, "error": err}), 400
        else:
            payment_method = None

        filters = {
            "category": category,
            "payment_method": payment_method,
            "start_date": request.args.get("start_date") or None,
            "end_date": request.args.get("end_date") or None,
            "search": (request.args.get("search") or "").strip() or None,
            "min_amount": min_amt,
            "max_amount": max_amt,
            "sort_by": request.args.get("sort_by", "date_desc"),
        }
        items = ExpenseModel.list_by_user(user_id, filters)
        total = round(sum(float(item["amount"]) for item in items), 2)
        return jsonify({"success": True, "expenses": items, "total_amount": total, "count": len(items)}), 200

    @staticmethod
    def create_expense():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        description, err = validate_text(data.get("description"), "Description", required=True, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount, err = validate_positive_decimal(data.get("amount"), "Amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        tx_date, err = validate_date(data.get("transaction_date"), "Transaction date")
        if err:
            return jsonify({"success": False, "error": err}), 400

        payment_method, err = validate_choice(
            data.get("payment_method", "UPI"), Config.PAYMENT_METHODS, "Payment method"
        )
        if err:
            return jsonify({"success": False, "error": err}), 400

        notes, err = validate_text(data.get("notes"), "Notes", required=False, max_len=1000)
        if err:
            return jsonify({"success": False, "error": err}), 400

        # Always compute ML prediction metadata for transparency & correction tracking
        ml_pred = MLService.predict_category_for_user(user_id, description, float(amount))
        predicted_category = data.get("predicted_category") or ml_pred.get("predicted_category")
        confidence = data.get("prediction_confidence")
        if confidence is None:
            confidence = ml_pred.get("confidence")

        chosen_category = data.get("category")
        if chosen_category:
            category, err = validate_choice(chosen_category, Config.EXPENSE_CATEGORIES, "Category")
            if err:
                return jsonify({"success": False, "error": err}), 400
        else:
            category = predicted_category if predicted_category in Config.EXPENSE_CATEGORIES else "Other"

        was_corrected = bool(predicted_category and category != predicted_category)

        record = ExpenseModel.create(
            user_id=user_id,
            description=description,
            amount=amount,
            transaction_date=tx_date,
            category=category,
            predicted_category=predicted_category,
            prediction_confidence=confidence,
            was_corrected=was_corrected,
            payment_method=payment_method,
            notes=notes or None,
        )
        return jsonify({
            "success": True,
            "message": "Expense added successfully.",
            "expense": record,
            "ml_prediction": ml_pred,
        }), 201

    @staticmethod
    def update_expense(expense_id):
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        description, err = validate_text(data.get("description"), "Description", required=True, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount, err = validate_positive_decimal(data.get("amount"), "Amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        tx_date, err = validate_date(data.get("transaction_date"), "Transaction date")
        if err:
            return jsonify({"success": False, "error": err}), 400

        category, err = validate_choice(data.get("category"), Config.EXPENSE_CATEGORIES, "Category")
        if err:
            return jsonify({"success": False, "error": err}), 400

        payment_method, err = validate_choice(
            data.get("payment_method", "UPI"), Config.PAYMENT_METHODS, "Payment method"
        )
        if err:
            return jsonify({"success": False, "error": err}), 400

        notes, err = validate_text(data.get("notes"), "Notes", required=False, max_len=1000)
        if err:
            return jsonify({"success": False, "error": err}), 400

        updated = ExpenseModel.update(
            user_id=user_id,
            expense_id=expense_id,
            description=description,
            amount=amount,
            transaction_date=tx_date,
            category=category,
            payment_method=payment_method,
            notes=notes or None,
        )
        if not updated:
            return jsonify({"success": False, "error": "Expense record not found."}), 404
        return jsonify({"success": True, "message": "Expense updated successfully.", "expense": updated}), 200

    @staticmethod
    def delete_expense(expense_id):
        user_id = get_current_user_id()
        deleted = ExpenseModel.delete(user_id, expense_id)
        if not deleted:
            return jsonify({"success": False, "error": "Expense record not found."}), 404
        return jsonify({"success": True, "message": "Expense deleted successfully."}), 200

    @staticmethod
    def list_all_transactions():
        """Return unified chronological ledger of income + expenses for the Transactions page."""
        user_id = get_current_user_id()
        tx_type = (request.args.get("type") or "all").lower()
        search = (request.args.get("search") or "").strip() or None
        start_date = request.args.get("start_date") or None
        end_date = request.args.get("end_date") or None
        category = request.args.get("category") or None
        sort_by = request.args.get("sort_by", "date_desc")

        min_amt, err = _parse_optional_decimal(request.args.get("min_amount"), "Minimum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400
        max_amt, err = _parse_optional_decimal(request.args.get("max_amount"), "Maximum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        combined = []
        if tx_type in ("all", "expense"):
            exp_filters = {
                "search": search,
                "start_date": start_date,
                "end_date": end_date,
                "category": category if (category and category != "All") else None,
                "min_amount": min_amt,
                "max_amount": max_amt,
            }
            for e in ExpenseModel.list_by_user(user_id, exp_filters):
                combined.append({
                    "id": e["expense_id"],
                    "type": "expense",
                    "title": e["description"],
                    "category": e["category"],
                    "amount": e["amount"],
                    "transaction_date": e["transaction_date"],
                    "payment_method": e["payment_method"],
                    "predicted_category": e.get("predicted_category"),
                    "prediction_confidence": e.get("prediction_confidence"),
                    "was_corrected": e.get("was_corrected", False),
                    "notes": e.get("notes") or "",
                })

        if tx_type in ("all", "income"):
            inc_filters = {
                "search": search,
                "start_date": start_date,
                "end_date": end_date,
                "source": category if (category and category in Config.INCOME_SOURCES) else None,
                "min_amount": min_amt,
                "max_amount": max_amt,
            }
            for i in IncomeModel.list_by_user(user_id, inc_filters):
                combined.append({
                    "id": i["income_id"],
                    "type": "income",
                    "title": i.get("description") or i["source"],
                    "category": i["source"],
                    "amount": i["amount"],
                    "transaction_date": i["transaction_date"],
                    "payment_method": "Bank / Direct",
                    "predicted_category": None,
                    "prediction_confidence": None,
                    "was_corrected": False,
                    "notes": i.get("description") or "",
                })

        if sort_by == "date_asc":
            combined.sort(key=lambda x: (x["transaction_date"], x["id"]))
        elif sort_by == "amount_desc":
            combined.sort(key=lambda x: (x["amount"], x["transaction_date"]), reverse=True)
        elif sort_by == "amount_asc":
            combined.sort(key=lambda x: (x["amount"], x["transaction_date"]))
        else:
            combined.sort(key=lambda x: (x["transaction_date"], x["id"]), reverse=True)

        return jsonify({"success": True, "transactions": combined, "count": len(combined)}), 200
