from datetime import date

import pytest
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    create_engine,
)
from sqlalchemy.pool import StaticPool

from backend import database
from backend import main


@pytest.fixture
def test_database(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    schema = MetaData()

    branches = Table(
        "BRANCH",
        schema,
        Column("branch_id", Integer, primary_key=True),
        Column("branch_name", String(80), nullable=False),
        Column("ifsc_code", String(15), nullable=False, unique=True),
        Column("city", String(60), nullable=False),
        Column("contact_no", String(15)),
    )
    customers = Table(
        "CUSTOMER",
        schema,
        Column("customer_id", Integer, primary_key=True),
        Column("customer_name", String(80), nullable=False),
        Column("address", String(120), nullable=False),
        Column("phone", String(15)),
        Column("email", String(80), nullable=False, unique=True),
        Column("kyc_status", String(16), nullable=False, default="Pending"),
    )
    Table(
        "EMPLOYEE",
        schema,
        Column("employee_id", Integer, primary_key=True),
        Column("branch_id", ForeignKey("BRANCH.branch_id"), nullable=False),
        Column("employee_name", String(80), nullable=False),
        Column("designation", String(50), nullable=False),
        Column("salary", Numeric(10, 2), nullable=False),
        Column("contact_no", String(15)),
    )
    accounts = Table(
        "ACCOUNT",
        schema,
        Column("account_id", Integer, primary_key=True),
        Column("customer_id", ForeignKey("CUSTOMER.customer_id"), nullable=False),
        Column("branch_id", ForeignKey("BRANCH.branch_id"), nullable=False),
        Column("account_type", String(20), nullable=False),
        Column("balance", Numeric(12, 2), nullable=False, default=0),
        Column("opened_date", Date, nullable=False),
        Column("account_status", String(16), nullable=False, default="Active"),
    )
    Table(
        "TRANSACTION",
        schema,
        Column("transaction_id", Integer, primary_key=True),
        Column("account_id", ForeignKey("ACCOUNT.account_id"), nullable=False),
        Column("transaction_type", String(20), nullable=False),
        Column("amount", Numeric(12, 2), nullable=False),
        Column("transaction_date", DateTime, nullable=False),
        Column("balance_after", Numeric(12, 2), nullable=False),
    )
    Table(
        "INVESTMENT",
        schema,
        Column("investment_id", Integer, primary_key=True),
        Column("customer_id", ForeignKey("CUSTOMER.customer_id"), nullable=False),
        Column("account_id", ForeignKey("ACCOUNT.account_id"), nullable=False),
        Column("investment_type", String(40), nullable=False),
        Column("invested_amount", Numeric(12, 2), nullable=False),
        Column("interest_rate", Numeric(5, 2), nullable=False, default=0),
        Column("start_date", Date, nullable=False),
        Column("maturity_date", Date, nullable=False),
        Column("maturity_amount", Numeric(12, 2), nullable=False),
        Column("investment_status", String(16)),
        Column("remarks", String(100)),
    )
    Table(
        "CIBIL_SCORE",
        schema,
        Column("score_id", Integer, primary_key=True),
        Column("customer_id", ForeignKey("CUSTOMER.customer_id"), nullable=False),
        Column("cibil_score", Integer, nullable=False),
        Column("score_date", Date, nullable=False),
        Column("score_band", String(16), nullable=False),
        Column("remarks", String(100)),
    )
    schema.create_all(engine)

    with engine.begin() as connection:
        connection.execute(
            branches.insert().values(
                branch_id=1,
                branch_name="Main Branch",
                ifsc_code="TEST0001001",
                city="Mumbai",
            )
        )
        connection.execute(
            customers.insert().values(
                customer_id=1,
                customer_name="Asha Rao",
                address="Mumbai",
                email="asha@example.test",
                kyc_status="Verified",
            )
        )
        connection.execute(
            accounts.insert().values(
                account_id=1,
                customer_id=1,
                branch_id=1,
                account_type="Savings",
                balance=100,
                opened_date=date(2025, 1, 1),
                account_status="Active",
            )
        )

    database.metadata.clear()
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(main, "engine", engine)
    yield engine
    database.metadata.clear()
    engine.dispose()
