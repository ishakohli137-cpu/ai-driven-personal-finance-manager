"""Database operations for user income records."""

from backend.database.db import get_db_cursor, serialize_row, serialize_rows


class IncomeModel:
    """Data-access layer for the income table."""

    SORT_CLAUSES = {
        "date_desc": "transaction_date DESC, income_id DESC",
        "date_asc": "transaction_date ASC, income_id ASC",
        "amount_desc": "amount DESC, transaction_date DESC",
        "amount_asc": "amount ASC, transaction_date DESC",
    }

    @staticmethod
    def list_by_user(user_id, filters=None):
        filters = filters or {}
        clauses = ["user_id = %s"]
        params = [user_id]

        if filters.get("source"):
            clauses.append("source = %s")
            params.append(filters["source"])

        if filters.get("start_date"):
            clauses.append("transaction_date >= %s")
            params.append(filters["start_date"])

        if filters.get("end_date"):
            clauses.append("transaction_date <= %s")
            params.append(filters["end_date"])

        if filters.get("search"):
            clauses.append("(LOWER(COALESCE(description, '')) LIKE %s OR LOWER(source) LIKE %s)")
            term = f"%{filters['search'].lower()}%"
            params.extend([term, term])

        if filters.get("min_amount") is not None:
            clauses.append("amount >= %s")
            params.append(filters["min_amount"])

        if filters.get("max_amount") is not None:
            clauses.append("amount <= %s")
            params.append(filters["max_amount"])

        order_by = IncomeModel.SORT_CLAUSES.get(
            filters.get("sort_by", "date_desc"), "transaction_date DESC, income_id DESC"
        )
        where_sql = " AND ".join(clauses)

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                f"""
                SELECT income_id, user_id, source, amount, transaction_date,
                       description, created_at, updated_at
                FROM income
                WHERE {where_sql}
                ORDER BY {order_by}
                """,
                tuple(params),
            )
            return serialize_rows(cursor.fetchall())

    @staticmethod
    def get_by_id(user_id, income_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT income_id, user_id, source, amount, transaction_date,
                       description, created_at, updated_at
                FROM income
                WHERE income_id = %s AND user_id = %s
                """,
                (income_id, user_id),
            )
            return serialize_row(cursor.fetchone())

    @staticmethod
    def create(user_id, source, amount, transaction_date, description=None):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO income (user_id, source, amount, transaction_date, description)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, source, amount, transaction_date, description),
            )
            income_id = cursor.lastrowid
        return IncomeModel.get_by_id(user_id, income_id)

    @staticmethod
    def update(user_id, income_id, source, amount, transaction_date, description=None):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE income
                SET source = %s,
                    amount = %s,
                    transaction_date = %s,
                    description = %s
                WHERE income_id = %s AND user_id = %s
                """,
                (source, amount, transaction_date, description, income_id, user_id),
            )
            if cursor.rowcount == 0:
                return None
        return IncomeModel.get_by_id(user_id, income_id)

    @staticmethod
    def delete(user_id, income_id):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                "DELETE FROM income WHERE income_id = %s AND user_id = %s",
                (income_id, user_id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def monthly_totals(user_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT DATE_FORMAT(transaction_date, '%Y-%m') AS month,
                       COALESCE(SUM(amount), 0) AS total_income,
                       COUNT(*) AS income_count
                FROM income
                WHERE user_id = %s
                GROUP BY DATE_FORMAT(transaction_date, '%Y-%m')
                ORDER BY month ASC
                """,
                (user_id,),
            )
            return serialize_rows(cursor.fetchall())
