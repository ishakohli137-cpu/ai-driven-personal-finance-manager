"""Flask REST API entry point for AI-Driven Personal Finance Manager."""

import os
import sys
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from mysql.connector import Error as MySQLError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.database.db import test_db_connection
from backend.routes.analytics_routes import analytics_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.budget_routes import budget_bp
from backend.routes.expense_routes import expense_bp
from backend.routes.income_routes import income_bp
from backend.routes.ml_routes import ml_bp


FRONTEND_DIR = PROJECT_ROOT / "frontend"


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    CORS(
        app,
        supports_credentials=True,
        origins=app.config.get("CORS_ORIGINS", ["http://127.0.0.1:5500"]),
    )

    # Register REST API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(income_bp)
    app.register_blueprint(expense_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(ml_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        db_status = {"connected": False}
        try:
            info = test_db_connection()
            db_status = {"connected": True, "database": info.get("db_name"), "version": info.get("version")}
        except Exception as exc:
            db_status = {"connected": False, "error": str(exc)}

        return jsonify({
            "success": True,
            "service": "AI-Driven Personal Finance Manager API",
            "database": db_status,
            "models": {
                "category_model_present": Path(Config.CATEGORY_MODEL_PATH).exists(),
                "prediction_model_present": Path(Config.EXPENSE_PREDICTION_MODEL_PATH).exists(),
                "cluster_model_present": Path(Config.SPENDING_CLUSTER_MODEL_PATH).exists(),
            },
        }), 200

    # Serve decoupled frontend static pages when accessed directly on port 5000
    @app.route("/", methods=["GET"])
    def serve_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:filename>", methods=["GET"])
    def serve_frontend(filename):
        if filename.startswith("api/"):
            return jsonify({"success": False, "error": "API endpoint not found."}), 404
        target = FRONTEND_DIR / filename
        if target.is_file():
            return send_from_directory(FRONTEND_DIR, filename)
        return jsonify({"success": False, "error": "Resource not found."}), 404

    # Global exception handlers
    @app.errorhandler(404)
    def handle_404(_err):
        return jsonify({"success": False, "error": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def handle_405(_err):
        return jsonify({"success": False, "error": "HTTP method not allowed."}), 405

    @app.errorhandler(MySQLError)
    def handle_mysql_error(err):
        return jsonify({"success": False, "error": f"Database error: {err.msg}"}), 500

    @app.errorhandler(Exception)
    def handle_generic_error(err):
        if app.config.get("DEBUG"):
            return jsonify({"success": False, "error": f"Server error: {str(err)}"}), 500
        return jsonify({"success": False, "error": "An unexpected internal server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=Config.API_HOST, port=Config.API_PORT, debug=Config.DEBUG)
