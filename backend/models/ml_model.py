"""Database operations for predictions, ML metrics, recommendations, and categories."""

import json
from backend.database.db import get_db_cursor, serialize_row, serialize_rows


class MLDataModel:
    """Data-access layer for predictions, ml_model_metrics, recommendations, and categories."""

    @staticmethod
    def list_categories(cat_type=None):
        with get_db_cursor(dictionary=True) as cursor:
            if cat_type:
                cursor.execute(
                    "SELECT * FROM categories WHERE type = %s ORDER BY category_id ASC",
                    (cat_type,),
                )
            else:
                cursor.execute("SELECT * FROM categories ORDER BY type ASC, category_id ASC")
            return serialize_rows(cursor.fetchall())

    @staticmethod
    def save_prediction(
        user_id,
        target_month,
        predicted_amount,
        months_used,
        r2_score=None,
        mae_value=None,
        rmse_value=None,
        actual_amount=None,
        notes=None,
    ):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO predictions (
                    user_id, target_month, predicted_amount, actual_amount,
                    model_name, months_used, r2_score, mae_value, rmse_value,
                    is_estimate, notes
                )
                VALUES (%s, %s, %s, %s, 'LinearRegression', %s, %s, %s, %s, TRUE, %s)
                ON DUPLICATE KEY UPDATE
                    predicted_amount = VALUES(predicted_amount),
                    actual_amount = COALESCE(VALUES(actual_amount), actual_amount),
                    months_used = VALUES(months_used),
                    r2_score = VALUES(r2_score),
                    mae_value = VALUES(mae_value),
                    rmse_value = VALUES(rmse_value),
                    notes = VALUES(notes)
                """,
                (
                    user_id,
                    target_month,
                    predicted_amount,
                    actual_amount,
                    months_used,
                    r2_score,
                    mae_value,
                    rmse_value,
                    notes,
                ),
            )

    @staticmethod
    def get_predictions(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT p.*,
                       (
                           SELECT COALESCE(SUM(e.amount), 0)
                           FROM expenses e
                           WHERE e.user_id = p.user_id
                             AND DATE_FORMAT(e.transaction_date, '%Y-%m') = p.target_month
                       ) AS live_actual_amount
                FROM predictions p
                WHERE p.user_id = %s
                ORDER BY p.target_month DESC
                """,
                (user_id,),
            )
            return serialize_rows(cursor.fetchall())

    @staticmethod
    def upsert_model_metric(model_name, model_type, metrics_dict, dataset_size, model_path):
        metrics_json = json.dumps(metrics_dict)
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO ml_model_metrics (model_name, model_type, metrics_json, dataset_size, model_path)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    model_type = VALUES(model_type),
                    metrics_json = VALUES(metrics_json),
                    dataset_size = VALUES(dataset_size),
                    model_path = VALUES(model_path),
                    trained_at = CURRENT_TIMESTAMP
                """,
                (model_name, model_type, metrics_json, dataset_size, model_path),
            )

    @staticmethod
    def get_all_model_metrics():
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM ml_model_metrics ORDER BY model_name ASC")
            rows = serialize_rows(cursor.fetchall())
            for row in rows:
                if isinstance(row.get("metrics_json"), str):
                    try:
                        row["metrics_json"] = json.loads(row["metrics_json"])
                    except ValueError:
                        pass
            return rows

    @staticmethod
    def replace_user_recommendations(user_id, recs):
        """Refresh active recommendations for a user from the rule engine."""
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute("DELETE FROM recommendations WHERE user_id = %s", (user_id,))
            for rec in recs:
                cursor.execute(
                    """
                    INSERT INTO recommendations (user_id, category, severity, title, message, metric_value)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        rec["category"],
                        rec["severity"],
                        rec["title"],
                        rec["message"],
                        rec.get("metric_value"),
                    ),
                )

    @staticmethod
    def get_user_recommendations(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT * FROM recommendations
                WHERE user_id = %s
                ORDER BY FIELD(severity, 'alert', 'warning', 'info', 'success'), recommendation_id ASC
                """,
                (user_id,),
            )
            return serialize_rows(cursor.fetchall())
