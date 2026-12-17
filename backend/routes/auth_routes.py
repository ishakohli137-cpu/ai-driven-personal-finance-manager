"""Authentication, profile, and preferences API routes."""

from flask import Blueprint

from backend.controllers.auth_controller import AuthController
from backend.utils.auth_middleware import login_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    return AuthController.register()


@auth_bp.route("/login", methods=["POST"])
def login():
    return AuthController.login()


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    return AuthController.logout()


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    return AuthController.me()


@auth_bp.route("/profile", methods=["PUT"])
@login_required
def update_profile():
    return AuthController.update_profile()


@auth_bp.route("/change-password", methods=["PUT"])
@login_required
def change_password():
    return AuthController.change_password()


@auth_bp.route("/preferences", methods=["GET"])
@login_required
def get_preferences():
    return AuthController.get_preferences()


@auth_bp.route("/preferences", methods=["PUT"])
@login_required
def update_preferences():
    return AuthController.update_preferences()
