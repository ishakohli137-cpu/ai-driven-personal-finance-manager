"""Authentication and authorization middleware decorators."""

from functools import wraps
from flask import session, jsonify


def login_required(view_func):
    """Protect API endpoints by ensuring an authenticated user session exists."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"success": False, "error": "Authentication required. Please log in."}), 401
        return view_func(*args, **kwargs)
    return wrapped


def get_current_user_id():
    """Return the authenticated user's ID from the Flask session."""
    return session.get("user_id")
