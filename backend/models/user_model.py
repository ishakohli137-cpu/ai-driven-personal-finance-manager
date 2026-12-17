"""Database operations for users and user preferences."""

from backend.database.db import get_db_cursor, serialize_row


class UserModel:
    """Data-access layer for users and user_preferences tables."""

    @staticmethod
    def find_by_email(email):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, phone, occupation,
                       monthly_income_goal, created_at, updated_at
                FROM users
                WHERE email = %s
                """,
                (email,),
            )
            return cursor.fetchone()

    @staticmethod
    def find_by_id(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT user_id, full_name, email, phone, occupation,
                       monthly_income_goal, created_at, updated_at
                FROM users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            return serialize_row(cursor.fetchone())

    @staticmethod
    def find_auth_by_id(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT user_id, email, password_hash FROM users WHERE user_id = %s",
                (user_id,),
            )
            return cursor.fetchone()

    @staticmethod
    def create_user(full_name, email, password_hash, phone=None, occupation=None, monthly_income_goal=0):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password_hash, phone, occupation, monthly_income_goal)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (full_name, email, password_hash, phone, occupation, monthly_income_goal),
            )
            user_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO user_preferences (user_id)
                VALUES (%s)
                """,
                (user_id,),
            )
            return user_id

    @staticmethod
    def update_profile(user_id, full_name, phone, occupation, monthly_income_goal):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE users
                SET full_name = %s,
                    phone = %s,
                    occupation = %s,
                    monthly_income_goal = %s
                WHERE user_id = %s
                """,
                (full_name, phone, occupation, monthly_income_goal, user_id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def update_password(user_id, new_password_hash):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE user_id = %s",
                (new_password_hash, user_id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def get_preferences(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT * FROM user_preferences WHERE user_id = %s",
                (user_id,),
            )
            prefs = cursor.fetchone()
            if not prefs:
                with get_db_cursor(dictionary=True, commit=True) as write_cursor:
                    write_cursor.execute(
                        "INSERT IGNORE INTO user_preferences (user_id) VALUES (%s)",
                        (user_id,),
                    )
                cursor.execute(
                    "SELECT * FROM user_preferences WHERE user_id = %s",
                    (user_id,),
                )
                prefs = cursor.fetchone()
            return serialize_row(prefs)

    @staticmethod
    def update_preferences(user_id, data):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE user_preferences
                SET currency = %s,
                    currency_symbol = %s,
                    default_payment_method = %s,
                    budget_alert_75 = %s,
                    budget_alert_90 = %s,
                    budget_alert_100 = %s,
                    auto_categorize_enabled = %s,
                    low_confidence_threshold = %s,
                    theme = %s
                WHERE user_id = %s
                """,
                (
                    data["currency"],
                    data["currency_symbol"],
                    data["default_payment_method"],
                    bool(data["budget_alert_75"]),
                    bool(data["budget_alert_90"]),
                    bool(data["budget_alert_100"]),
                    bool(data["auto_categorize_enabled"]),
                    data["low_confidence_threshold"],
                    data["theme"],
                    user_id,
                ),
            )
            return UserModel.get_preferences(user_id)
