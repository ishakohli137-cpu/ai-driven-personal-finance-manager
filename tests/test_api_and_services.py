"""API, Authentication, Authorization, CRUD, Validation, and Recommendation Engine Tests.

These tests verify Flask routes, input validation, authorization, and integration
with the MySQL database configured in .env.
"""

import uuid
import pytest

from backend.app import create_app
from backend.database.db import test_db_connection


@pytest.fixture(scope="module")
def app():
    return create_app({"TESTING": True})


def _mysql_available():
    try:
        test_db_connection()
        return True
    except Exception:
        return False


def test_health_endpoint(app):
    client = app.test_client()
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True


def test_protected_routes_require_auth(app):
    client = app.test_client()
    for path in ["/api/auth/me", "/api/income", "/api/expenses", "/api/budgets", "/api/dashboard"]:
        res = client.get(path)
        assert res.status_code == 401


@pytest.mark.skipif(not _mysql_available(), reason="MySQL database is not reachable with current .env settings")
def test_end_to_end_user_workflow_and_isolation(app):
    client_a = app.test_client()
    client_b = app.test_client()

    email_a = f"test_a_{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"test_b_{uuid.uuid4().hex[:8]}@example.com"

    # 1. Registration & validation
    bad_reg = client_a.post("/api/auth/register", json={"full_name": "Bad", "email": "not-an-email", "password": "123"})
    assert bad_reg.status_code == 400

    reg_a = client_a.post(
        "/api/auth/register",
        json={"full_name": "User A", "email": email_a, "password": "Password@123"},
    )
    assert reg_a.status_code == 201

    reg_b = client_b.post(
        "/api/auth/register",
        json={"full_name": "User B", "email": email_b, "password": "Password@123"},
    )
    assert reg_b.status_code == 201

    # 2. Income CRUD
    inc_res = client_a.post(
        "/api/income",
        json={"source": "Salary", "amount": 50000, "transaction_date": "2026-04-01", "description": "April Salary"},
    )
    assert inc_res.status_code == 201
    income_id = inc_res.get_json()["income"]["income_id"]

    # User B cannot delete User A's income
    forbidden_del = client_b.delete(f"/api/income/{income_id}")
    assert forbidden_del.status_code == 404

    # 3. Expense CRUD & ML prediction
    exp_res = client_a.post(
        "/api/expenses",
        json={
            "description": "Swiggy lunch delivery",
            "amount": 450,
            "transaction_date": "2026-04-05",
            "payment_method": "UPI",
        },
    )
    assert exp_res.status_code == 201
    expense_id = exp_res.get_json()["expense"]["expense_id"]

    # 4. Budget CRUD & threshold alert
    bud_res = client_a.post(
        "/api/budgets",
        json={"category": "Food", "budget_month": "2026-04", "amount_limit": 500},
    )
    assert bud_res.status_code == 201
    budgets_list = client_a.get("/api/budgets?month=2026-04").get_json()
    assert len(budgets_list["alerts"]) >= 1  # 450/500 = 90%

    # 5. Dashboard & recommendations
    dash = client_a.get("/api/dashboard?month=2026-04")
    assert dash.status_code == 200
    dash_json = dash.get_json()
    assert dash_json["summary"]["total_income"] == 50000.0
    assert len(dash_json["ml_insights"]["recommendations"]) >= 1

    # 6. Logout & re-login
    assert client_a.post("/api/auth/logout").status_code == 200
    assert client_a.get("/api/auth/me").status_code == 401
    assert client_a.post("/api/auth/login", json={"email": email_a, "password": "Password@123"}).status_code == 200

    # Cleanup
    assert client_a.delete(f"/api/expenses/{expense_id}").status_code == 200
    assert client_a.delete(f"/api/income/{income_id}").status_code == 200
