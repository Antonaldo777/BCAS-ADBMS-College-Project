from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.config import settings
from backend.database import get_table
from backend.main import app


def admin_client(monkeypatch):
    monkeypatch.setattr(settings, "db_user", "test_admin")
    monkeypatch.setattr(settings, "db_password", "test-password")
    client = TestClient(app)
    response = client.post(
        "/api/auth/login",
        json={"username": "test_admin", "password": "test-password"},
    )
    assert response.status_code == 200
    return client


def test_dashboard_and_integrity_checks_use_reflected_tables(
    monkeypatch, test_database
):
    assert test_database.dialect.name == "sqlite"
    client = admin_client(monkeypatch)

    dashboard = client.get("/api/dashboard")

    assert dashboard.status_code == 200
    assert dashboard.json()["counts"]["accounts"] == 1
    assert float(dashboard.json()["summary"]["total_balance"]) == 100
    assert dashboard.json()["branch_summary"][0]["branch_name"] == "Main Branch"

    checks = client.get("/api/integrity")

    assert checks.status_code == 200
    assert all(check["issues"] == 0 for check in checks.json())


def test_admin_crud_search_and_safely_processes_transactions(
    monkeypatch, test_database
):
    client = admin_client(monkeypatch)

    created = client.post(
        "/api/entities/branches",
        json={
            "branch_name": "City Office",
            "ifsc_code": "TEST0002002",
            "city": "Delhi",
        },
    )
    assert created.status_code == 201
    assert created.json()["branch_name"] == "City Office"

    search = client.get("/api/entities/customers?q=Asha")
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["records"][0]["email"] == "asha@example.test"

    deposit = client.post(
        "/api/transactions",
        json={"account_id": 1, "transaction_type": "Deposit", "amount": "25.50"},
    )
    assert deposit.status_code == 201
    assert float(deposit.json()["balance_after"]) == 125.5

    protected_balance = client.patch(
        "/api/entities/accounts/1",
        json={"balance": 0},
    )
    assert protected_balance.status_code == 422

    insufficient_withdrawal = client.post(
        "/api/transactions",
        json={"account_id": 1, "transaction_type": "Withdrawal", "amount": "200.00"},
    )
    assert insufficient_withdrawal.status_code == 409
    excessive_deposit = client.post(
        "/api/transactions",
        json={
            "account_id": 1,
            "transaction_type": "Deposit",
            "amount": "9999999999.99",
        },
    )
    assert excessive_deposit.status_code == 409

    with test_database.connect() as connection:
        account = connection.execute(
            select(get_table("accounts").c.balance)
        ).scalar_one()
        transactions = connection.execute(
            select(get_table("transactions"))
        ).mappings().all()

    assert account == Decimal("125.50")
    assert len(transactions) == 1
