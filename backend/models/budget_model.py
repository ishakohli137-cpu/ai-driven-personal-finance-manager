"""Database operations for monthly and category-wise budgets."""

from backend.database.db import get_db_cursor, serialize_row, serialize_rows


class BudgetModel:
    """Data-access layer for the budgets table."""

    @staticmethod
    def list_with_utilization(user_id, budget_month=None):
        """List budgets alongside actual spent amounts calculated from expenses."""
        clauses = ["b.user_id = %s"]
        params = [user_id]
        if budget_month:
            clauses.append("b.budget_month = %s")
            params.append(budget_month)
        where_sql = " AND ".join(clauses)

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                f"""
                SELECT
                    b.budget_id,
                    b.user_id,
                    b.category,
                    b.budget_month,
                    b.amount_limit,
                    b.notes,
                    b.created_at,
                    b.updated_at,
                    COALESCE((
                        SELECT SUM(e.amount)
                        FROM expenses e
                        WHERE e.user_id = b.user_id
                          AND DATE_FORMAT(e.transaction_date, '%Y-%m') = b.budget_month
                          AND (b.category = 'Overall' OR e.category = b.category)
                    ), 0) AS amount_spent
                FROM budgets b
                WHERE {where_sql}
                ORDER BY b.budget_month DESC, (b.category = 'Overall') DESC, b.category ASC
                """,
                tuple(params),
            )
            rows = serialize_rows(cursor.fetchall())

        for row in rows:
            limit_val = row["amount_limit"]
            spent_val = row["amount_spent"]
            remaining = round(limit_val - spent_val, 2)
            utilization = round((spent_val / limit_val) * 100, 2) if limit_val > 0 else 0.0
            row["remaining_amount"] = remaining
            row["utilization_pct"] = utilization
            if utilization >= 100:
                row["alert_level"] = "100%"
                row["status"] = "Exceeded"
            elif utilization >= 90:
                row["alert_level"] = "90%"
                row["status"] = "Critical"
            elif utilization >= 75:
                row["alert_level"] = "75%"
                row["status"] = "Warning"
            else:
                row["alert_level"] = None
                row["status"] = "On Track"
        return rows

    @staticmethod
    def get_by_id(user_id, budget_id):
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT budget_id, user_id, category, budget_month, amount_limit,
                       notes, created_at, updated_at
                FROM budgets
                WHERE budget_id = %s AND user_id = %s
                """,
                (budget_id, user_id),
            )
            return serialize_row(cursor.fetchone())

    @staticmethod
    def upsert(user_id, category, budget_month, amount_limit, notes=None):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO budgets (user_id, category, budget_month, amount_limit, notes)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    amount_limit = VALUES(amount_limit),
                    notes = VALUES(notes)
                """,
                (user_id, category, budget_month, amount_limit, notes),
            )
            cursor.execute(
                """
                SELECT budget_id FROM budgets
                WHERE user_id = %s AND category = %s AND budget_month = %s
                """,
                (user_id, category, budget_month),
            )
            row = cursor.fetchone()
            return row["budget_id"] if row else None

    @staticmethod
    def update(user_id, budget_id, category, budget_month, amount_limit, notes=None):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE budgets
                SET category = %s,
                    budget_month = %s,
                    amount_limit = %s,
                    notes = %s
                WHERE budget_id = %s AND user_id = %s
                """,
                (category, budget_month, amount_limit, notes, budget_id, user_id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def delete(user_id, budget_id):
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                "DELETE FROM budgets WHERE budget_id = %s AND user_id = %s",
                (budget_id, user_id),
            )
            return cursor.rowcount > 0
