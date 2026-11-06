from fastapi.testclient import TestClient
from pymysql.err import OperationalError
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError as SQLAlchemyOperationalError

from backend.config import settings
from backend import main
from backend.main import app, database_http_exception


def test_admin_can_sign_in_and_sign_out(monkeypatch):
    monkeypatch.setattr(settings, "db_user", "test_admin")
    monkeypatch.setattr(settings, "db_password", "test-password")
    monkeypatch.setattr(main, "engine", create_engine("sqlite://"))
    client = TestClient(app)

    response = client.post(
        "/api/auth/login",
        json={"username": "test_admin", "password": "test-password"},
    )

    assert response.status_code == 200
    assert response.json() == {"username": "test_admin"}
    assert client.get("/api/auth/me").json() == {"username": "test_admin"}
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_invalid_credentials_do_not_create_a_session(monkeypatch):
    monkeypatch.setattr(settings, "db_user", "test_admin")
    monkeypatch.setattr(settings, "db_password", "test-password")
    monkeypatch.setattr(main, "engine", create_engine("sqlite://"))
    client = TestClient(app)

    response = client.post(
        "/api/auth/login",
        json={"username": "someone_else", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_data_endpoints_require_admin_authentication():
    client = TestClient(app)

    assert client.get("/api/entities").status_code == 401
    assert client.get("/api/dashboard").status_code == 401
    assert client.post(
        "/api/transactions",
        json={"account_id": 1, "transaction_type": "Deposit", "amount": "10.00"},
    ).status_code == 401


def test_transaction_type_is_validated_before_database_access(monkeypatch):
    monkeypatch.setattr(settings, "db_user", "test_admin")
    monkeypatch.setattr(settings, "db_password", "test-password")
    monkeypatch.setattr(main, "engine", create_engine("sqlite://"))
    client = TestClient(app)
    client.post(
        "/api/auth/login",
        json={"username": "test_admin", "password": "test-password"},
    )

    response = client.post(
        "/api/transactions",
        json={"account_id": 1, "transaction_type": "Transfer", "amount": "10.00"},
    )

    assert response.status_code == 422
    assert "Deposit or Withdrawal" in response.json()["detail"]


def test_mysql_access_denied_explains_how_to_fix_credentials(monkeypatch):
    monkeypatch.setattr(settings, "db_user", "test_admin")
    error = SQLAlchemyOperationalError(
        "SELECT 1",
        {},
        OperationalError(1045, "Access denied; password must stay private"),
    )

    response = database_http_exception(error)

    assert response.status_code == 503
    assert "test_admin@127.0.0.1" in response.detail
    assert "DB_PASSWORD" in response.detail
    assert "private" not in response.detail


def test_admin_cannot_sign_in_when_database_rejects_configured_password(
    monkeypatch,
):
    class RejectingEngine:
        def connect(self):
            raise SQLAlchemyOperationalError(
                "SELECT 1",
                {},
                OperationalError(1045, "Access denied; password must stay private"),
            )

    monkeypatch.setattr(settings, "db_user", "test_admin")
    monkeypatch.setattr(settings, "db_password", "test-password")
    monkeypatch.setattr(main, "engine", RejectingEngine())
    client = TestClient(app)

    response = client.post(
        "/api/auth/login",
        json={"username": "test_admin", "password": "test-password"},
    )

    assert response.status_code == 503
    assert "DB_PASSWORD" in response.json()["detail"]
    assert "private" not in response.text
    assert client.get("/api/auth/me").status_code == 401
