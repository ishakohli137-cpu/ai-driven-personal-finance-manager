"""Rule-based Personalized Financial Recommendation Engine.

Generates dynamic recommendations strictly from MySQL calculations and
the three local ML models (Random Forest, Linear Regression, K-Means).
No external APIs, LLMs, or anomaly detection logic are used.
"""

from backend.models.budget_model import BudgetModel
from backend.models.ml_model import MLDataModel
from backend.models.user_model import UserModel
from backend.services.analytics_service import AnalyticsService
from backend.services.ml_service import MLService


class RecommendationService:
    """Dynamic Python rule engine producing actionable personal finance insights."""

    @staticmethod
    def generate_for_user(user_id, month=None, save_to_db=True):
        prefs = UserModel.get_preferences(user_id)
        sym = prefs.get("currency_symbol", "₹")

        dashboard = AnalyticsService.get_dashboard_summary(user_id, month=month)
        active_month = dashboard["active_month"]
        summary = dashboard["summary"]
        cat_dist = dashboard["charts"]["category_distribution"]
        monthly_series = dashboard["charts"]["monthly_series"]
        budgets = BudgetModel.list_with_utilization(user_id, budget_month=active_month)

        prediction = MLService.get_expense_prediction_for_user(user_id, persist=False)
        clustering = MLService.get_spending_cluster_for_user(user_id, month=active_month)

        recs = []

        # 1. Linear Regression Next-Month Expense Prediction Rule
        if prediction.get("has_sufficient_data") and prediction.get("predicted_amount") is not None:
            pred_amt = prediction["predicted_amount"]
            target_m = prediction["target_month"]
            recs.append({
                "category": "prediction",
                "severity": "info",
                "title": "Next Month Expense Forecast",
                "message": (
                    f"Your predicted expenses for {target_m} are {sym}{pred_amt:,.0f} "
                    f"(Linear Regression estimate). Plan your budget accordingly."
                ),
                "metric_value": f"{sym}{pred_amt:,.0f}",
            })
        else:
            recs.append({
                "category": "prediction",
                "severity": "info",
                "title": "Build Expense History for Forecasting",
                "message": (
                    f"Record expenses across at least 3 distinct months to unlock "
                    f"Linear Regression next-month forecasting (currently {prediction.get('months_available', 0)} month(s))."
                ),
                "metric_value": f"{prediction.get('months_available', 0)}/3 months",
            })

        # 2. Dominant Category Spending Rule
        if cat_dist and summary["total_expenses"] > 0:
            top_cat = cat_dist[0]
            pct = top_cat["percentage"]
            cat_name = top_cat["category"]
            severity = "warning" if pct >= 30 else "info"
            recs.append({
                "category": "spending",
                "severity": severity,
                "title": f"Top Spending Driver: {cat_name}",
                "message": (
                    f"{cat_name} contributes {pct:.1f}% ({sym}{top_cat['total_amount']:,.0f}) "
                    f"of your {active_month} expenditure."
                ),
                "metric_value": f"{pct:.1f}%",
            })

        # 3. K-Means Spending Behavior Cluster Rule
        if clustering.get("has_sufficient_data"):
            profile_label = clustering["profile_label"]
            avg_cluster_exp = (clustering.get("cluster_averages") or {}).get("monthly_expenses", 0)
            user_exp = summary["total_expenses"]
            severity = "warning" if "High" in profile_label else ("success" if "Low" in profile_label or "Saver" in profile_label else "info")
            recs.append({
                "category": "cluster",
                "severity": severity,
                "title": "Spending Behavior Profile",
                "message": (
                    f"Your current spending profile belongs to the {profile_label} cluster. "
                    f"Your {active_month} expenses are {sym}{user_exp:,.0f} compared to this cluster's "
                    f"average of {sym}{avg_cluster_exp:,.0f}."
                ),
                "metric_value": profile_label,
            })

        # 4. Month-over-Month Savings Rate & Expense Trend Rules
        if len(monthly_series) >= 2:
            prev_m = monthly_series[-2]
            curr_m = monthly_series[-1]

            if curr_m["income"] > 0 and prev_m["income"] > 0:
                diff_sav = round(curr_m["savings_percentage"] - prev_m["savings_percentage"], 1)
                if diff_sav < -2.0:
                    recs.append({
                        "category": "savings",
                        "severity": "warning",
                        "title": "Savings Rate Declined",
                        "message": (
                            f"Your savings rate has decreased from {prev_m['savings_percentage']:.1f}% "
                            f"({prev_m['month']}) to {curr_m['savings_percentage']:.1f}% ({curr_m['month']})."
                        ),
                        "metric_value": f"{diff_sav:+.1f}%",
                    })
                elif diff_sav > 2.0:
                    recs.append({
                        "category": "savings",
                        "severity": "success",
                        "title": "Savings Rate Improved",
                        "message": (
                            f"Your savings rate improved from {prev_m['savings_percentage']:.1f}% "
                            f"to {curr_m['savings_percentage']:.1f}% compared with {prev_m['month']}."
                        ),
                        "metric_value": f"{diff_sav:+.1f}%",
                    })

            if prev_m["expenses"] > 0:
                exp_change_pct = ((curr_m["expenses"] - prev_m["expenses"]) / prev_m["expenses"]) * 100
                if exp_change_pct > 10:
                    recs.append({
                        "category": "spending",
                        "severity": "warning",
                        "title": "Monthly Expenses Increasing",
                        "message": (
                            f"Your monthly expenses in {curr_m['month']} ({sym}{curr_m['expenses']:,.0f}) "
                            f"increased by {exp_change_pct:.1f}% compared with {prev_m['month']} ({sym}{prev_m['expenses']:,.0f})."
                        ),
                        "metric_value": f"+{exp_change_pct:.1f}%",
                    })
                elif exp_change_pct < -8:
                    recs.append({
                        "category": "spending",
                        "severity": "success",
                        "title": "Monthly Expenses Reduced",
                        "message": (
                            f"You reduced monthly spending by {abs(exp_change_pct):.1f}% in {curr_m['month']} "
                            f"compared with {prev_m['month']}."
                        ),
                        "metric_value": f"{exp_change_pct:.1f}%",
                    })

        # 5. Budget Threshold Utilization Rules (75%, 90%, 100%)
        for b in budgets:
            util = b["utilization_pct"]
            cat_label = "overall monthly" if b["category"] == "Overall" else b["category"]
            if util >= 100 and prefs.get("budget_alert_100", True):
                recs.append({
                    "category": "budget",
                    "severity": "alert",
                    "title": f"Budget Exceeded: {b['category']}",
                    "message": (
                        f"You have consumed {util:.0f}% ({sym}{b['amount_spent']:,.0f} of "
                        f"{sym}{b['amount_limit']:,.0f}) of your {cat_label} budget."
                    ),
                    "metric_value": f"{util:.0f}%",
                })
            elif util >= 90 and prefs.get("budget_alert_90", True):
                recs.append({
                    "category": "budget",
                    "severity": "alert",
                    "title": f"Critical Budget Alert: {b['category']}",
                    "message": (
                        f"You have consumed {util:.0f}% of your {cat_label} budget. "
                        f"Only {sym}{b['remaining_amount']:,.0f} remains."
                    ),
                    "metric_value": f"{util:.0f}%",
                })
            elif util >= 75 and prefs.get("budget_alert_75", True):
                recs.append({
                    "category": "budget",
                    "severity": "warning",
                    "title": f"Budget Warning: {b['category']}",
                    "message": (
                        f"You have consumed {util:.0f}% of your {cat_label} budget. "
                        f"Monitor {cat_label} spending for the rest of {active_month}."
                    ),
                    "metric_value": f"{util:.0f}%",
                })

        # 6. Negative Savings / No Budget Fallback Guidance
        if summary["total_income"] > 0 and summary["current_savings"] < 0:
            recs.append({
                "category": "savings",
                "severity": "alert",
                "title": "Expenses Exceed Income",
                "message": (
                    f"In {active_month}, your expenses ({sym}{summary['total_expenses']:,.0f}) exceed "
                    f"your recorded income ({sym}{summary['total_income']:,.0f}) by "
                    f"{sym}{abs(summary['current_savings']):,.0f}."
                ),
                "metric_value": f"-{sym}{abs(summary['current_savings']):,.0f}",
            })

        if not budgets and summary["total_expenses"] > 0:
            recs.append({
                "category": "budget",
                "severity": "info",
                "title": "Set Monthly Budgets",
                "message": (
                    f"You have no budgets configured for {active_month}. Create monthly overall "
                    f"and category budgets to receive 75%, 90%, and 100% utilization alerts."
                ),
                "metric_value": "No budgets",
            })

        if save_to_db and recs:
            MLDataModel.replace_user_recommendations(user_id, recs)

        return recs
