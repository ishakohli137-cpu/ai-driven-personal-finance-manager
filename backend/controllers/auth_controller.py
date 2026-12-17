"""Authentication, profile, and user preferences controller."""

from flask import request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

from backend.config import Config
from backend.models.user_model import UserModel
from backend.utils.auth_middleware import get_current_user_id
from backend.utils.validators import (
    validate_email,
    validate_password,
    validate_positive_decimal,
    validate_text,
    validate_choice,
)


class AuthController:
    """Handles user registration, login, logout, profile, password, and settings."""

    @staticmethod
    def register():
        data = request.get_json(silent=True) or {}
        full_name, err = validate_text(data.get("full_name"), "Full name", required=True, max_len=120)
        if err:
            return jsonify({"success": False, "error": err}), 400

        email = validate_email(data.get("email"))
        if not email:
            return jsonify({"success": False, "error": "Please provide a valid email address."}), 400

        password = data.get("password", "")
        ok, err = validate_password(password)
        if not ok:
            return jsonify({"success": False, "error": err}), 400

        phone, err = validate_text(data.get("phone"), "Phone", required=False, max_len=20)
        if err:
            return jsonify({"success": False, "error": err}), 400

        occupation, err = validate_text(data.get("occupation"), "Occupation", required=False, max_len=100)
        if err:
            return jsonify({"success": False, "error": err}), 400

        goal_val = data.get("monthly_income_goal", 0)
        goal_dec, err = validate_positive_decimal(goal_val, "Monthly income goal", allow_zero=True)
        if err:
            return jsonify({"success": False, "error": err}), 400

        existing = UserModel.find_by_email(email)
        if existing:
            return jsonify({"success": False, "error": "An account with this email already exists."}), 409

        password_hash = generate_password_hash(password, method="pbkdf2:sha256")
        user_id = UserModel.create_user(
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            phone=phone or None,
            occupation=occupation or None,
            monthly_income_goal=goal_dec,
        )

        session.clear()
        session.permanent = True
        session["user_id"] = user_id
        session["email"] = email

        user = UserModel.find_by_id(user_id)
        prefs = UserModel.get_preferences(user_id)
        return jsonify({
            "success": True,
            "message": "Account registered successfully.",
            "user": user,
            "preferences": prefs,
        }), 201

    @staticmethod
    def login():
        data = request.get_json(silent=True) or {}
        email = validate_email(data.get("email"))
        password = data.get("password") or ""

        if not email or not password:
            return jsonify({"success": False, "error": "Email and password are required."}), 400

        user_record = UserModel.find_by_email(email)
        if not user_record or not check_password_hash(user_record["password_hash"], password):
            return jsonify({"success": False, "error": "Invalid email or password."}), 401

        session.clear()
        session.permanent = True
        session["user_id"] = user_record["user_id"]
        session["email"] = user_record["email"]

        user = UserModel.find_by_id(user_record["user_id"])
        prefs = UserModel.get_preferences(user_record["user_id"])
        return jsonify({
            "success": True,
            "message": "Logged in successfully.",
            "user": user,
            "preferences": prefs,
        }), 200

    @staticmethod
    def logout():
        session.clear()
        return jsonify({"success": True, "message": "Logged out successfully."}), 200

    @staticmethod
    def me():
        user_id = get_current_user_id()
        user = UserModel.find_by_id(user_id)
        if not user:
            session.clear()
            return jsonify({"success": False, "error": "User session not found."}), 401
        prefs = UserModel.get_preferences(user_id)
        return jsonify({"success": True, "user": user, "preferences": prefs}), 200

    @staticmethod
    def update_profile():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        full_name, err = validate_text(data.get("full_name"), "Full name", required=True, max_len=120)
        if err:
            return jsonify({"success": False, "error": err}), 400

        phone, err = validate_text(data.get("phone"), "Phone", required=False, max_len=20)
        if err:
            return jsonify({"success": False, "error": err}), 400

        occupation, err = validate_text(data.get("occupation"), "Occupation", required=False, max_len=100)
        if err:
            return jsonify({"success": False, "error": err}), 400

        goal_dec, err = validate_positive_decimal(
            data.get("monthly_income_goal", 0), "Monthly income goal", allow_zero=True
        )
        if err:
            return jsonify({"success": False, "error": err}), 400

        UserModel.update_profile(
            user_id=user_id,
            full_name=full_name,
            phone=phone or None,
            occupation=occupation or None,
            monthly_income_goal=goal_dec,
        )
        updated = UserModel.find_by_id(user_id)
        return jsonify({"success": True, "message": "Profile updated successfully.", "user": updated}), 200

    @staticmethod
    def change_password():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        current_password = data.get("current_password") or ""
        new_password = data.get("new_password") or ""

        if not current_password:
            return jsonify({"success": False, "error": "Current password is required."}), 400

        ok, err = validate_password(new_password)
        if not ok:
            return jsonify({"success": False, "error": err}), 400

        auth_user = UserModel.find_auth_by_id(user_id)
        if not auth_user or not check_password_hash(auth_user["password_hash"], current_password):
            return jsonify({"success": False, "error": "Current password is incorrect."}), 400

        if current_password == new_password:
            return jsonify({"success": False, "error": "New password must differ from current password."}), 400

        new_hash = generate_password_hash(new_password, method="pbkdf2:sha256")
        UserModel.update_password(user_id, new_hash)
        return jsonify({"success": True, "message": "Password changed successfully."}), 200

    @staticmethod
    def get_preferences():
        user_id = get_current_user_id()
        prefs = UserModel.get_preferences(user_id)
        return jsonify({"success": True, "preferences": prefs}), 200

    @staticmethod
    def update_preferences():
        user_id = get_current_user_id()
        data = request.get_json(silent=True) or {}

        currency_map = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}
        currency = str(data.get("currency", "INR")).strip().upper()
        if currency not in currency_map:
            return jsonify({"success": False, "error": "Unsupported currency."}), 400

        payment_method, err = validate_choice(
            data.get("default_payment_method", "UPI"), Config.PAYMENT_METHODS, "Default payment method"
        )
        if err:
            return jsonify({"success": False, "error": err}), 400

        try:
            threshold = float(data.get("low_confidence_threshold", 0.45))
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "Low confidence threshold must be numeric."}), 400
        if threshold < 0.1 or threshold > 0.9:
            return jsonify({"success": False, "error": "Threshold must be between 0.10 and 0.90."}), 400

        theme = str(data.get("theme", "light")).strip().lower()
        if theme not in ("light", "dark"):
            theme = "light"

        updated = UserModel.update_preferences(
            user_id,
            {
                "currency": currency,
                "currency_symbol": currency_map[currency],
                "default_payment_method": payment_method,
                "budget_alert_75": bool(data.get("budget_alert_75", True)),
                "budget_alert_90": bool(data.get("budget_alert_90", True)),
                "budget_alert_100": bool(data.get("budget_alert_100", True)),
                "auto_categorize_enabled": bool(data.get("auto_categorize_enabled", True)),
                "low_confidence_threshold": round(threshold, 2),
                "theme": theme,
            },
        )
        return jsonify({
            "success": True,
            "message": "Preferences updated successfully.",
            "preferences": updated,
        }), 200
