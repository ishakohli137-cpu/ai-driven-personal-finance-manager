"""Database operations for user expense records and ML label tracking."""

from backend.database.db import get_db_cursor, serialize_row, serialize_rows


class ExpenseModel:
    """Data-access layer for the expenses table."""

    SORT_CLAUSES = {
        "date_desc": "transaction_date DESC, expense_id DESC",
        "date_asc": "transaction_date ASC, expense_id ASC",
        "amount_desc": "amount DESC, transaction_date DESC",
        "amount_asc": "amount ASC, transaction_date DESC",
        "category_asc": "category ASC, transaction_date DESC",
    }

    @staticmethod
    def list_by_user(user_id, filters=None):
        filters = filters or {}
        clauses = ["user_id = %s"]
        params = [user_id]

        if filters.get("category"):
            clauses.append("category = %s")
            params.append(filters["category"])

        if filters.get("payment_method"):
            clauses.append("payment_method = %s")
            params.append(filters["payment_method"])

        if filters.get("start_date"):
            clauses.append("transaction_date >= %s")
            params.append(filters["start_date"])

        if filters.get("end_date"):
            clauses.append("transaction_date <= %s")
            params.append(filters["end_date"])

        if filters.get("search"):
            clauses.append(
                "(LOWER(description) LIKE %s OR LOWER(COALESCE(notes, '')) LIKE %s OR LOWER(category) LIKE %s)"
            )
            term = f"%{filters['search'].lower()}%"
            params.extend([term, term, term])

        if filters.get("min_amount") is not None:
            clauses.append("amount >= %s")
            params.append(filters["min_amount"])

        if filters.get("max_amount") is not None:
            clauses.append("amount <= %s")
            params.append(filters["max_amount"])

        order_by = ExpenseModel.SORT_CLAUSES.get(
            filters.get("sort_by", "date_desc"), "transaction_date DESC, expense_id DESC"
        )
        where_sql = " AND ".join(clauses)

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                f"""
                SELECT expense_id, user_id, description, amount, transaction_date,
                       category, predicted_category, prediction_confidence,
                       was_corrected, payment_method, notes, created_at, updated_at
                FROM expenses
                WHERE {where_sql}
                ORDER BY {order_by}
                """,
                tuple(params),
            )
            return serialize_rows(cursor.fetchall())

    @staticmethod
    def get_by_id(user_id, expense_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT expense_id, user_id, description, amount, transaction_date,
                       category, predicted_category, prediction_confidence,
                       was_corrected, payment_method, notes, created_at, updated_at
                FROM expenses
                WHERE expense_id = %s AND user_id = %s
                """,
                (expense_id, user_id),
            )
            return serialize_row(cursor.fetchone())

    @staticmethod
    def create(
        user_id,
        description,
        amount,
        transaction_date,
        category,
        predicted_category=None,
        prediction_confidence=None,
        was_corrected=False,
        payment_method="UPI",
        notes=None,
    ):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO expenses (
                    user_id, description, amount, transaction_date, category,
                    predicted_category, prediction_confidence, was_corrected,
                    payment_method, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    description,
                    amount,
                    transaction_date,
                    category,
                    predicted_category,
                    prediction_confidence,
                    bool(was_corrected),
                    payment_method,
                    notes,
                ),
            )
            expense_id = cursor.lastrowid
        return ExpenseModel.get_by_id(user_id, expense_id)

    @staticmethod
    def update(
        user_id,
        expense_id,
        description,
        amount,
        transaction_date,
        category,
        payment_method,
        notes=None,
    ):
        existing = ExpenseModel.get_by_id(user_id, expense_id)
        if not existing:
            return None

        predicted_cat = existing.get("predicted_category")
        was_corrected = bool(predicted_cat and category != predicted_cat)

        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE expenses
                SET description = %s,
                    amount = %s,
                    transaction_date = %s,
                    category = %s,
                    was_corrected = %s,
                    payment_method = %s,
                    notes = %s
                WHERE expense_id = %s AND user_id = %s
                """,
                (
                    description,
                    amount,
                    transaction_date,
                    category,
                    was_corrected,
                    payment_method,
                    notes,
                    expense_id,
                    user_id,
                ),
            )
        return ExpenseModel.get_by_id(user_id, expense_id)

    @staticmethod
    def delete(user_id, expense_id):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                "DELETE FROM expenses WHERE expense_id = %s AND user_id = %s",
                (expense_id, user_id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def monthly_totals(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT DATE_FORMAT(transaction_date, '%Y-%m') AS month,
                       COALESCE(SUM(amount), 0) AS total_expenses,
                       COUNT(*) AS transaction_count,
                       COALESCE(AVG(amount), 0) AS avg_amount
                FROM expenses
                WHERE user_id = %s
                GROUP BY DATE_FORMAT(transaction_date, '%Y-%m')
                ORDER BY month ASC
                """,
                (user_id,),
            )
            return serialize_rows(cursor.fetchall())

    @staticmethod
    def list_corrected_labels(user_id=None):
        """Fetch user-corrected expense labels for potential retraining."""
        with get_db_cursor(dictionary=True) as cursor:
            if user_id is not None:
                cursor.execute(
                    """
                    SELECT expense_id, user_id, description, amount, transaction_date,
                           category AS corrected_category, predicted_category,
                           prediction_confidence, was_corrected
                    FROM expenses
                    WHERE user_id = %s AND was_corrected = TRUE
                    ORDER BY updated_at DESC
                    """,
                    (user_id,),
                )
            else:
                cursor.execute(
                    """
                    SELECT expense_id, user_id, description, amount, transaction_date,
                           category AS corrected_category, predicted_category,
                           prediction_confidence, was_corrected
                    FROM expenses
                    WHERE was_corrected = TRUE
                    ORDER BY updated_at DESC
                    """
                )
            return serialize_rows(cursor.fetchall())
