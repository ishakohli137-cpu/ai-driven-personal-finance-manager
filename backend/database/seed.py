"""Seed script to populate a demo academic user with 6 months of realistic financial records.

Usage:
    python backend/database/seed.py
"""

import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from werkzeug.security import generate_password_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.models.budget_model import BudgetModel
from backend.models.expense_model import ExpenseModel
from backend.models.income_model import IncomeModel
from backend.models.user_model import UserModel


DEMO_EMAIL = "demo@finmanager.local"
DEMO_PASSWORD = "DemoUser@123"


def seed_demo_user():
    """Create demo user (if absent) and insert 6 months of realistic transactions & budgets."""
    existing = UserModel.find_by_email(DEMO_EMAIL)
    if existing:
        print(f"Demo user already exists ({DEMO_EMAIL}, user_id={existing['user_id']}). Skipping duplicate seed.")
        return existing["user_id"]

    user_id = UserModel.create_user(
        full_name="Aarav Sharma",
        email=DEMO_EMAIL,
        password_hash=generate_password_hash(DEMO_PASSWORD, method="pbkdf2:sha256"),
        phone="+91-9876543210",
        occupation="BCA Final Year Student & Freelancer",
        monthly_income_goal=Decimal("50000.00"),
    )

    today = date.today()
    base_first = date(today.year, today.month, 1)

    # Build 6 chronological months ending in current month
    months = []
    for offset in range(5, -1, -1):
        m_total = (base_first.year * 12 + base_first.month - 1) - offset
        y, m = divmod(m_total, 12)
        months.append(date(y, m + 1, 1))

    monthly_sample_expenses = [
        ("Monthly flat rent UPI to landlord", "Rent", 12000, "Net Banking"),
        ("Swiggy dinner food order", "Food", 420, "UPI"),
        ("BigBasket monthly grocery delivery", "Food", 1950, "UPI"),
        ("Uber cab ride to campus", "Transport", 260, "UPI"),
        ("Metro card smart recharge", "Transport", 600, "Debit Card"),
        ("BSES electricity power bill", "Bills", 1850, "Net Banking"),
        ("JioFiber broadband WiFi bill", "Bills", 849, "UPI"),
        ("Amazon online electronics shopping", "Shopping", 2299, "Credit Card"),
        ("Netflix monthly OTT plan", "Entertainment", 499, "Credit Card"),
        ("Apollo Pharmacy medicines", "Healthcare", 480, "UPI"),
        ("Udemy Python machine learning course", "Education", 699, "Debit Card"),
    ]

    for idx, month_start in enumerate(months):
        growth = 1.0 + (idx * 0.04)
        # Income entries
        IncomeModel.create(
            user_id=user_id,
            source="Salary",
            amount=Decimal("38000.00"),
            transaction_date=month_start + timedelta(days=1),
            description="Monthly stipend / junior developer salary",
        )
        IncomeModel.create(
            user_id=user_id,
            source="Freelancing",
            amount=Decimal(str(round(7500 + idx * 900, 2))),
            transaction_date=month_start + timedelta(days=14),
            description="Web development freelance milestone",
        )

        # Expense entries (scaled slightly per month so Linear Regression observes realistic trend)
        for j, (desc, cat, amt, method) in enumerate(monthly_sample_expenses):
            tx_day = min(month_start.day + (j * 2) + 1, 27)
            tx_date = date(month_start.year, month_start.month, tx_day)
            if tx_date > today:
                tx_date = today
            scaled_amt = Decimal(str(round(amt * (1.0 if cat == "Rent" else growth), 2)))
            ExpenseModel.create(
                user_id=user_id,
                description=desc,
                amount=scaled_amt,
                transaction_date=tx_date,
                category=cat,
                predicted_category=cat,
                prediction_confidence=0.88,
                was_corrected=False,
                payment_method=method,
                notes="Seeded academic sample record",
            )

    curr_month_str = today.strftime("%Y-%m")
    BudgetModel.upsert(user_id, "Overall", curr_month_str, Decimal("32000.00"), "Overall monthly spending cap")
    BudgetModel.upsert(user_id, "Food", curr_month_str, Decimal("4500.00"), "Groceries & dining budget")
    BudgetModel.upsert(user_id, "Shopping", curr_month_str, Decimal("3000.00"), "Retail & online shopping limit")
    BudgetModel.upsert(user_id, "Bills", curr_month_str, Decimal("3500.00"), "Utilities & internet")

    print(f"Seeded demo user successfully!")
    print(f"  Email   : {DEMO_EMAIL}")
    print(f"  Password: {DEMO_PASSWORD}")
    return user_id


if __name__ == "__main__":
    seed_demo_user()
