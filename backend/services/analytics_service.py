"""Financial analytics and dashboard calculation service using MySQL records."""

from datetime import date
import numpy as np
import pandas as pd

from backend.database.db import get_db_cursor, serialize_rows
from backend.models.budget_model import BudgetModel
from backend.models.expense_model import ExpenseModel
from backend.models.income_model import IncomeModel
from backend.utils.validators import current_month_str


class AnalyticsService:
    """Computes dashboard summaries, time-series aggregations, and KPIs from MySQL."""

    @staticmethod
    def get_active_month(user_id, requested_month=None):
        """Return requested month or current month (or latest month with user records if current has none)."""
        if requested_month:
            return requested_month
        curr = current_month_str()
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT COUNT(*) AS cnt FROM (
                    SELECT transaction_date FROM expenses
                    WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                    UNION ALL
                    SELECT transaction_date FROM income
                    WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                ) t
                """,
                (user_id, curr, user_id, curr),
            )
            row = cursor.fetchone()
            if row and row["cnt"] > 0:
                return curr

            cursor.execute(
                """
                SELECT MAX(DATE_FORMAT(transaction_date, '%%Y-%%m')) AS latest_month
                FROM (
                    SELECT transaction_date FROM expenses WHERE user_id = %s
                    UNION ALL
                    SELECT transaction_date FROM income WHERE user_id = %s
                ) combined
                """,
                (user_id, user_id),
            )
            latest = cursor.fetchone()
            return latest["latest_month"] if latest and latest["latest_month"] else curr

    @staticmethod
    def get_monthly_income_vs_expense(user_id):
        """Combine monthly income and monthly expenses into unified chronological series."""
        income_rows = IncomeModel.monthly_totals(user_id)
        expense_rows = ExpenseModel.monthly_totals(user_id)

        inc_map = {r["month"]: r["total_income"] for r in income_rows}
        exp_map = {r["month"]: r["total_expenses"] for r in expense_rows}
        all_months = sorted(set(inc_map.keys()) | set(exp_map.keys()))

        series = []
        for m in all_months:
            inc = round(float(inc_map.get(m, 0.0)), 2)
            exp = round(float(exp_map.get(m, 0.0)), 2)
            sav = round(inc - exp, 2)
            sav_pct = round((sav / inc) * 100, 2) if inc > 0 else 0.0
            series.append({
                "month": m,
                "income": inc,
                "expenses": exp,
                "savings": sav,
                "savings_percentage": sav_pct,
            })
        return series

    @staticmethod
    def get_dashboard_summary(user_id, month=None):
        """Calculate all KPI cards and chart datasets for the main dashboard."""
        active_month = AnalyticsService.get_active_month(user_id, month)

        with get_db_cursor(dictionary=True) as cursor:
            # Selected/active month totals
            cursor.execute(
                """
                SELECT COALESCE(SUM(amount), 0) AS total_income, COUNT(*) AS income_count
                FROM income
                WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                """,
                (user_id, active_month),
            )
            inc_row = cursor.fetchone()

            cursor.execute(
                """
                SELECT COALESCE(SUM(amount), 0) AS total_expenses,
                       COUNT(*) AS expense_count,
                       COUNT(DISTINCT transaction_date) AS active_days
                FROM expenses
                WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                """,
                (user_id, active_month),
            )
            exp_row = cursor.fetchone()

            # Overall lifetime totals for context
            cursor.execute(
                "SELECT COALESCE(SUM(amount), 0) AS all_income FROM income WHERE user_id = %s",
                (user_id,),
            )
            all_inc = float(cursor.fetchone()["all_income"])

            cursor.execute(
                "SELECT COALESCE(SUM(amount), 0) AS all_expenses, COUNT(*) AS all_tx FROM expenses WHERE user_id = %s",
                (user_id,),
            )
            all_exp_row = cursor.fetchone()

            # Category breakdown for active month
            cursor.execute(
                """
                SELECT category,
                       COALESCE(SUM(amount), 0) AS total_amount,
                       COUNT(*) AS tx_count
                FROM expenses
                WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                GROUP BY category
                ORDER BY total_amount DESC
                """,
                (user_id, active_month),
            )
            cat_rows = serialize_rows(cursor.fetchall())

        total_income = round(float(inc_row["total_income"]), 2)
        total_expenses = round(float(exp_row["total_expenses"]), 2)
        current_savings = round(total_income - total_expenses, 2)
        savings_pct = round((current_savings / total_income) * 100, 2) if total_income > 0 else 0.0

        total_transactions = int(inc_row["income_count"]) + int(exp_row["expense_count"])
        highest_cat = cat_rows[0]["category"] if cat_rows else "None"
        highest_cat_amount = cat_rows[0]["total_amount"] if cat_rows else 0.0

        # Average daily spending across elapsed days in active month (or days in month)
        year_num, month_num = map(int, active_month.split("-"))
        today = date.today()
        if year_num == today.year and month_num == today.month:
            days_denominator = max(today.day, 1)
        else:
            days_denominator = int(pd.Period(active_month, freq="M").days_in_month)
        avg_daily_spending = round(total_expenses / days_denominator, 2) if total_expenses > 0 else 0.0

        budgets = BudgetModel.list_with_utilization(user_id, budget_month=active_month)
        overall_budget = next((b for b in budgets if b["category"] == "Overall"), None)
        if overall_budget:
            budget_limit = overall_budget["amount_limit"]
            remaining_budget = overall_budget["remaining_amount"]
        elif budgets:
            budget_limit = round(sum(b["amount_limit"] for b in budgets), 2)
            remaining_budget = round(budget_limit - total_expenses, 2)
        else:
            budget_limit = 0.0
            remaining_budget = 0.0

        monthly_series = AnalyticsService.get_monthly_income_vs_expense(user_id)
        recent_expenses = ExpenseModel.list_by_user(user_id, {"sort_by": "date_desc"})[:6]

        for c in cat_rows:
            c["percentage"] = round((c["total_amount"] / total_expenses) * 100, 2) if total_expenses > 0 else 0.0

        return {
            "active_month": active_month,
            "summary": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "current_savings": current_savings,
                "savings_percentage": savings_pct,
                "budget_limit": budget_limit,
                "remaining_budget": remaining_budget,
                "total_transactions": total_transactions,
                "expense_transactions": int(exp_row["expense_count"]),
                "income_transactions": int(inc_row["income_count"]),
                "highest_spending_category": highest_cat,
                "highest_spending_amount": highest_cat_amount,
                "average_daily_spending": avg_daily_spending,
                "lifetime_income": round(all_inc, 2),
                "lifetime_expenses": round(float(all_exp_row["all_expenses"]), 2),
                "lifetime_expense_count": int(all_exp_row["all_tx"]),
            },
            "charts": {
                "monthly_series": monthly_series,
                "category_distribution": cat_rows,
                "budget_utilization": budgets,
            },
            "recent_expenses": recent_expenses,
        }

    @staticmethod
    def get_detailed_analytics(user_id, start_date=None, end_date=None, category=None):
        """Compute daily, weekly, monthly, yearly, and statistical analytics via Pandas."""
        filters = {}
        if start_date:
            filters["start_date"] = start_date
        if end_date:
            filters["end_date"] = end_date
        if category and category != "All":
            filters["category"] = category

        expenses = ExpenseModel.list_by_user(user_id, filters)
        incomes = IncomeModel.list_by_user(
            user_id,
            {k: v for k, v in filters.items() if k in ("start_date", "end_date")},
        )

        if not expenses:
            return {
                "has_data": False,
                "kpis": {
                    "total_expenses": 0.0,
                    "total_income": round(sum(i["amount"] for i in incomes), 2),
                    "transaction_count": 0,
                    "average_transaction": 0.0,
                    "highest_expense": 0.0,
                    "highest_expense_desc": None,
                    "lowest_expense": 0.0,
                    "lowest_expense_desc": None,
                },
                "daily": [],
                "weekly": [],
                "monthly": [],
                "yearly": [],
                "category_breakdown": [],
                "income_vs_expenses": AnalyticsService.get_monthly_income_vs_expense(user_id),
                "budget_performance": BudgetModel.list_with_utilization(user_id),
            }

        df = pd.DataFrame(expenses)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
        df["date_dt"] = pd.to_datetime(df["transaction_date"])

        total_exp = round(float(df["amount"].sum()), 2)
        avg_tx = round(float(df["amount"].mean()), 2)
        max_idx = df["amount"].idxmax()
        min_idx = df["amount"].idxmin()

        # Daily aggregation
        daily_df = (
            df.groupby(df["date_dt"].dt.strftime("%Y-%m-%d"), as_index=False)["amount"]
            .sum()
            .rename(columns={"date_dt": "date", "amount": "total"})
        )
        # Groupby key series workaround so column name is explicit
        df["day_label"] = df["date_dt"].dt.strftime("%Y-%m-%d")
        daily = [
            {"label": k, "total": round(float(v), 2)}
            for k, v in df.groupby("day_label")["amount"].sum().sort_index().items()
        ]

        df["week_label"] = df["date_dt"].dt.strftime("%Y-W%W")
        weekly = [
            {"label": k, "total": round(float(v), 2)}
            for k, v in df.groupby("week_label")["amount"].sum().sort_index().items()
        ]

        df["month_label"] = df["date_dt"].dt.strftime("%Y-%m")
        monthly = [
            {"label": k, "total": round(float(v), 2)}
            for k, v in df.groupby("month_label")["amount"].sum().sort_index().items()
        ]

        df["year_label"] = df["date_dt"].dt.strftime("%Y")
        yearly = [
            {"label": k, "total": round(float(v), 2)}
            for k, v in df.groupby("year_label")["amount"].sum().sort_index().items()
        ]

        cat_group = (
            df.groupby("category", as_index=False)
            .agg(total=("amount", "sum"), count=("amount", "count"), average=("amount", "mean"))
            .sort_values("total", ascending=False)
        )
        category_breakdown = [
            {
                "category": row["category"],
                "total": round(float(row["total"]), 2),
                "count": int(row["count"]),
                "average": round(float(row["average"]), 2),
                "percentage": round((float(row["total"]) / total_exp) * 100, 2) if total_exp > 0 else 0.0,
            }
            for _, row in cat_group.iterrows()
        ]

        return {
            "has_data": True,
            "kpis": {
                "total_expenses": total_exp,
                "total_income": round(sum(float(i["amount"]) for i in incomes), 2),
                "transaction_count": int(len(df)),
                "average_transaction": avg_tx,
                "highest_expense": round(float(df.loc[max_idx, "amount"]), 2),
                "highest_expense_desc": str(df.loc[max_idx, "description"]),
                "lowest_expense": round(float(df.loc[min_idx, "amount"]), 2),
                "lowest_expense_desc": str(df.loc[min_idx, "description"]),
            },
            "daily": daily,
            "weekly": weekly,
            "monthly": monthly,
            "yearly": yearly,
            "category_breakdown": category_breakdown,
            "income_vs_expenses": AnalyticsService.get_monthly_income_vs_expense(user_id),
            "budget_performance": BudgetModel.list_with_utilization(user_id),
        }

    @staticmethod
    def build_user_cluster_features(user_id, month=None):
        """Build the 9 monthly features required by Model 3 (K-Means) from real MySQL data."""
        active_month = AnalyticsService.get_active_month(user_id, month)

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT COALESCE(SUM(amount), 0) AS monthly_income
                FROM income
                WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                """,
                (user_id, active_month),
            )
            inc = float(cursor.fetchone()["monthly_income"])

            cursor.execute(
                """
                SELECT
                    COALESCE(SUM(amount), 0) AS monthly_expenses,
                    COALESCE(AVG(amount), 0) AS avg_transaction_amount,
                    COUNT(*) AS transaction_frequency,
                    COALESCE(SUM(CASE WHEN category = 'Food' THEN amount ELSE 0 END), 0) AS food_expenditure,
                    COALESCE(SUM(CASE WHEN category = 'Shopping' THEN amount ELSE 0 END), 0) AS shopping_expenditure,
                    COALESCE(SUM(CASE WHEN category = 'Entertainment' THEN amount ELSE 0 END), 0) AS entertainment_expenditure
                FROM expenses
                WHERE user_id = %s AND DATE_FORMAT(transaction_date, '%%Y-%%m') = %s
                """,
                (user_id, active_month),
            )
            exp = cursor.fetchone()

        monthly_exp = float(exp["monthly_expenses"])
        savings_amt = round(inc - monthly_exp, 2)
        savings_pct = round((savings_amt / inc) * 100, 2) if inc > 0 else 0.0

        return active_month, {
            "monthly_income": round(inc, 2),
            "monthly_expenses": round(monthly_exp, 2),
            "avg_transaction_amount": round(float(exp["avg_transaction_amount"]), 2),
            "food_expenditure": round(float(exp["food_expenditure"]), 2),
            "shopping_expenditure": round(float(exp["shopping_expenditure"]), 2),
            "entertainment_expenditure": round(float(exp["entertainment_expenditure"]), 2),
            "savings_amount": savings_amt,
            "savings_percentage": savings_pct,
            "transaction_frequency": int(exp["transaction_frequency"]),
        }
