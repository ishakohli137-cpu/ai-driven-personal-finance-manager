"""Controller for Income CRUD and filtering."""

from flask import request, jsonify

from backend.config import Config
from backend.models.income_model import IncomeModel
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


class IncomeController:
    """Handles income creation, retrieval, updating, and deletion."""

    @staticmethod
    def list_income():
        user_id = get_current_user_id()
        min_amt, err = _parse_optional_decimal(request.args.get("min_amount"), "Minimum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400
        max_amt, err = _parse_optional_decimal(request.args.get("max_amount"), "Maximum amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        source = request.args.get("source")
        if source and source != "All":
            _, err = validate_choice(source, Config.INCOME_SOURCES, "Income source")
            if err:
                return jsonify({"success": False, "error": err}), 400
        else:
            source = None

        filters = {
            "source": source,
            "start_date": request.args.get("start_date") or None,
            "end_date": request.args.get("end_date") or None,
            "search": (request.args.get("search") or "").strip() or None,
            "min_amount": min_amt,
            "max_amount": max_amt,
            "sort_by": request.args.get("sort_by", "date_desc"),
        }
        items = IncomeModel.list_by_user(user_id, filters)
        total = round(sum(float(item["amount"]) for item in items), 2)
        return jsonify({"success": True, "income": items, "total_amount": total, "count": len(items)}), 200

    @staticmethod
    def create_income():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        source, err = validate_choice(data.get("source"), Config.INCOME_SOURCES, "Income source")
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount, err = validate_positive_decimal(data.get("amount"), "Amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        tx_date, err = validate_date(data.get("transaction_date"), "Transaction date")
        if err:
            return jsonify({"success": False, "error": err}), 400

        description, err = validate_text(data.get("description"), "Description", required=False, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        record = IncomeModel.create(
            user_id=user_id,
            source=source,
            amount=amount,
            transaction_date=tx_date,
            description=description or None,
        )
        return jsonify({"success": True, "message": "Income added successfully.", "income": record}), 201

    @staticmethod
    def update_income(income_id):
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        source, err = validate_choice(data.get("source"), Config.INCOME_SOURCES, "Income source")
        if err:
            return jsonify({"success": False, "error": err}), 400

        amount, err = validate_positive_decimal(data.get("amount"), "Amount")
        if err:
            return jsonify({"success": False, "error": err}), 400

        tx_date, err = validate_date(data.get("transaction_date"), "Transaction date")
        if err:
            return jsonify({"success": False, "error": err}), 400

        description, err = validate_text(data.get("description"), "Description", required=False, max_len=255)
        if err:
            return jsonify({"success": False, "error": err}), 400

        updated = IncomeModel.update(
            user_id=user_id,
            income_id=income_id,
            source=source,
            amount=amount,
            transaction_date=tx_date,
            description=description or None,
        )
        if not updated:
            return jsonify({"success": False, "error": "Income record not found."}), 404
        return jsonify({"success": True, "message": "Income updated successfully.", "income": updated}), 200

    @staticmethod
    def delete_income(income_id):
        user_id = get_current_user_id()
        deleted = IncomeModel.delete(user_id, income_id)
        if not deleted:
            return jsonify({"success": False, "error": "Income record not found."}), 404
        return jsonify({"success": True, "message": "Income deleted successfully."}), 200
