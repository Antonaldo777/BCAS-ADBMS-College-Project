import hmac
import logging
import os
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, NoReturn

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Integer,
    Numeric,
    String,
    Table,
    and_,
    case,
    cast,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.sql import ColumnElement
from starlette.middleware.sessions import SessionMiddleware

from .config import settings
from .database import ENTITY_TABLES, engine, get_table

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("bcas")
FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class TransactionRequest(BaseModel):
    account_id: int = Field(gt=0)
    transaction_type: str
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


def require_admin(request: Request) -> str:
    username = request.session.get("admin")
    if not username:
        raise HTTPException(status_code=401, detail="Admin sign-in required")
    return username


def labelize(value: str) -> str:
    return value.replace("_", " ").title()


def get_entity_table(entity: str) -> Table:
    try:
        return get_table(entity)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown data table") from exc


def read_row(row: Any) -> dict[str, Any]:
    return jsonable_encoder(dict(row))


def field_metadata(table: Table, entity: str) -> list[dict[str, Any]]:
    primary_keys = {column.name for column in table.primary_key.columns}
    fields = []
    for column in table.columns:
        column_type = column.type
        choices = getattr(column_type, "enums", None)
        if isinstance(column_type, DateTime):
            field_type = "datetime"
        elif isinstance(column_type, Date):
            field_type = "date"
        elif isinstance(column_type, Boolean):
            field_type = "boolean"
        elif isinstance(column_type, (Integer, Numeric)):
            field_type = "number"
        elif choices:
            field_type = "enum"
        else:
            field_type = "text"

        is_primary = column.name in primary_keys
        is_writable = not is_primary and not (
            entity == "accounts" and column.name == "balance"
        )
        fields.append(
            {
                "key": column.name,
                "label": labelize(column.name),
                "type": field_type,
                "choices": choices or [],
                "required": not column.nullable
                and column.default is None
                and column.server_default is None
                and not is_primary,
                "nullable": column.nullable,
                "primary": is_primary,
                "writable": is_writable,
            }
        )
    return fields


def normalize_payload(
    table: Table,
    entity: str,
    payload: dict[str, Any],
    *,
    creating: bool,
) -> dict[str, Any]:
    primary_keys = {column.name for column in table.primary_key.columns}
    writable = {
        column.name: column
        for column in table.columns
        if column.name not in primary_keys
        and not (entity == "accounts" and column.name == "balance")
        and column.computed is None
    }

    unknown = set(payload) - set(writable)
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Fields cannot be changed: {', '.join(sorted(unknown))}",
        )
    if not creating and not payload:
        raise HTTPException(status_code=422, detail="Provide at least one field")

    result: dict[str, Any] = {}
    for name, column in writable.items():
        if name not in payload:
            continue
        value = payload[name]
        if value == "" and column.nullable:
            value = None
        if value is None:
            if not column.nullable:
                raise HTTPException(status_code=422, detail=f"{labelize(name)} is required")
            result[name] = None
            continue

        choices = getattr(column.type, "enums", None)
        if choices and value not in choices:
            raise HTTPException(
                status_code=422,
                detail=f"{labelize(name)} must be one of: {', '.join(choices)}",
            )

        try:
            if isinstance(column.type, DateTime):
                parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                result[name] = parsed.replace(tzinfo=None)
            elif isinstance(column.type, Date):
                result[name] = date.fromisoformat(str(value))
            elif isinstance(column.type, Boolean):
                if isinstance(value, bool):
                    result[name] = value
                elif str(value).lower() in {"true", "1"}:
                    result[name] = True
                elif str(value).lower() in {"false", "0"}:
                    result[name] = False
                else:
                    raise ValueError
            elif isinstance(column.type, Integer):
                result[name] = int(value)
            elif isinstance(column.type, Numeric):
                number = Decimal(str(value))
                scale = column.type.scale or 0
                quantized = number.quantize(Decimal(1).scaleb(-scale))
                precision = column.type.precision
                if number != quantized or (
                    precision is not None
                    and abs(number) >= Decimal(10) ** (precision - scale)
                ):
                    raise ValueError
                result[name] = number
            else:
                text = str(value)
                max_length = getattr(column.type, "length", None)
                if max_length is not None and len(text) > max_length:
                    raise ValueError
                result[name] = text
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail=f"{labelize(name)} has an invalid value",
            ) from exc

    if creating:
        missing = [
            column.name
            for column in writable.values()
            if not column.nullable
            and column.default is None
            and column.server_default is None
            and column.name not in result
        ]
        if missing:
            raise HTTPException(
                status_code=422,
                detail=f"Required fields: {', '.join(labelize(name) for name in missing)}",
            )
    return result


def get_primary_key(table: Table, row_id: str) -> ColumnElement[Any]:
    primary_columns = list(table.primary_key.columns)
    if len(primary_columns) != 1:
        raise HTTPException(status_code=400, detail="This table has no single record ID")
    primary = primary_columns[0]
    try:
        key_value: Any = int(row_id) if isinstance(primary.type, Integer) else row_id
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Record ID must be a number") from exc
    return primary == key_value


def database_http_exception(error: SQLAlchemyError) -> HTTPException:
    mysql_error = getattr(error, "orig", None)
    error_args = getattr(mysql_error, "args", ())

    if error_args and error_args[0] == 1045:
        logger.error(
            "MySQL rejected the configured credentials for %s@%s",
            settings.db_user,
            settings.db_host,
        )
        return HTTPException(
            status_code=503,
            detail=(
                f"MySQL rejected the configured DB_USER credentials for "
                f"{settings.db_user}@{settings.db_host}. In MySQL Workbench, "
                "sign in as a database administrator and set a new password "
                "for that account. Set DB_PASSWORD to the same value in the "
                "project's .env file, then restart the BCAS API."
            ),
        )

    logger.error("A BCAS database operation failed", exc_info=error)
    return HTTPException(
        status_code=503,
        detail="Database operation failed. Check the MySQL service and BCAS_DB setup.",
    )


def raise_database_error(error: SQLAlchemyError) -> NoReturn:
    raise database_http_exception(error)


def verify_database_connection() -> None:
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    except SQLAlchemyError as exc:
        raise_database_error(exc)


def create_app() -> FastAPI:
    app = FastAPI(title="BCAS Admin", docs_url=None, redoc_url=None)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.app_secret_key or secrets.token_urlsafe(32),
        session_cookie="bcas_admin_session",
        max_age=60 * 60,
        same_site="strict",
        https_only=os.getenv("APP_HTTPS_ONLY", "false").lower() == "true",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.app_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(_request: Request, exc: SQLAlchemyError) -> Response:
        logger.debug("Database request failed at %s %s", _request.method, _request.url.path)
        error = database_http_exception(exc)
        return JSONResponse(
            content={"detail": error.detail},
            status_code=error.status_code,
        )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/auth/login")
    def login(payload: LoginRequest, request: Request) -> dict[str, str]:
        if not settings.db_password:
            raise HTTPException(
                status_code=503,
                detail="Set DB_PASSWORD in the local environment before signing in.",
            )
        correct_username = hmac.compare_digest(
            payload.username.encode("utf-8"),
            settings.db_user.encode("utf-8"),
        )
        correct_password = hmac.compare_digest(
            payload.password.encode("utf-8"),
            settings.db_password.encode("utf-8"),
        )
        if not correct_username or not correct_password:
            raise HTTPException(status_code=401, detail="Invalid admin credentials")
        verify_database_connection()
        request.session.clear()
        request.session["admin"] = settings.db_user
        return {"username": settings.db_user}

    @app.get("/api/auth/me")
    def current_admin(username: str = Depends(require_admin)) -> dict[str, str]:
        return {"username": username}

    @app.post("/api/auth/logout")
    def logout(request: Request) -> dict[str, str]:
        request.session.clear()
        return {"status": "signed out"}

    @app.get("/api/entities")
    def list_entities(_: str = Depends(require_admin)) -> list[dict[str, Any]]:
        try:
            with engine.connect() as connection:
                return [
                    {
                        "key": entity,
                        "name": labelize(table_name),
                        "count": connection.scalar(
                            select(func.count()).select_from(get_table(entity))
                        ),
                        "fields": field_metadata(get_table(entity), entity),
                        "read_only": entity == "transactions",
                    }
                    for entity, table_name in ENTITY_TABLES.items()
                ]
        except SQLAlchemyError as exc:
            raise_database_error(exc)
        return []

    @app.get("/api/entities/{entity}")
    def list_records(
        entity: str,
        q: str = Query(default="", max_length=100),
        limit: int = Query(default=25, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        _: str = Depends(require_admin),
    ) -> dict[str, Any]:
        table = get_entity_table(entity)
        primary_columns = list(table.primary_key.columns)
        if len(primary_columns) != 1:
            raise HTTPException(status_code=400, detail="Unsupported table key")
        statement = select(table)
        if q:
            filters = [
                cast(column, String).ilike(f"%{q}%")
                for column in table.columns
                if not column.primary_key
            ]
            statement = statement.where(or_(*filters))
        try:
            with engine.connect() as connection:
                total = connection.scalar(
                    select(func.count()).select_from(
                        statement.order_by(None).subquery()
                    )
                )
                statement = (
                    statement.order_by(primary_columns[0].desc())
                    .limit(limit)
                    .offset(offset)
                )
                records = [read_row(row) for row in connection.execute(statement).mappings()]
            return {
                "entity": entity,
                "fields": field_metadata(table, entity),
                "records": records,
                "total": total or 0,
                "limit": limit,
                "offset": offset,
                "read_only": entity == "transactions",
            }
        except SQLAlchemyError as exc:
            raise_database_error(exc)
        return {}

    @app.get("/api/entities/{entity}/{row_id}")
    def get_record(
        entity: str,
        row_id: str,
        _: str = Depends(require_admin),
    ) -> dict[str, Any]:
        table = get_entity_table(entity)
        try:
            with engine.connect() as connection:
                row = connection.execute(
                    select(table).where(get_primary_key(table, row_id))
                ).mappings().first()
            if row is None:
                raise HTTPException(status_code=404, detail="Record not found")
            return read_row(row)
        except SQLAlchemyError as exc:
            raise_database_error(exc)
        return {}

    @app.post("/api/entities/{entity}", status_code=201)
    def create_record(
        entity: str,
        payload: dict[str, Any],
        _: str = Depends(require_admin),
    ) -> dict[str, Any]:
        if entity == "transactions":
            raise HTTPException(
                status_code=405,
                detail="Create transactions through the deposit/withdrawal operation",
            )
        table = get_entity_table(entity)
        values = normalize_payload(table, entity, payload, creating=True)
        try:
            with engine.begin() as connection:
                result = connection.execute(table.insert().values(**values))
                primary = next(iter(table.primary_key.columns))
                row = connection.execute(
                    select(table).where(primary == result.inserted_primary_key[0])
                ).mappings().one()
            return read_row(row)
        except IntegrityError as exc:
            logger.info("Rejected invalid %s record", entity)
            raise HTTPException(
                status_code=409,
                detail="The record conflicts with existing data or a related record.",
            ) from exc

    @app.patch("/api/entities/{entity}/{row_id}")
    def update_record(
        entity: str,
        row_id: str,
        payload: dict[str, Any],
        _: str = Depends(require_admin),
    ) -> dict[str, Any]:
        if entity == "transactions":
            raise HTTPException(status_code=405, detail="Transaction history is read-only")
        table = get_entity_table(entity)
        values = normalize_payload(table, entity, payload, creating=False)
        predicate = get_primary_key(table, row_id)
        try:
            with engine.begin() as connection:
                result = connection.execute(update(table).where(predicate).values(**values))
                if result.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Record not found")
                row = connection.execute(
                    select(table).where(predicate)
                ).mappings().one()
            return read_row(row)
        except IntegrityError as exc:
            logger.info("Rejected invalid update to %s", entity)
            raise HTTPException(
                status_code=409,
                detail="The record conflicts with existing data or a related record.",
            ) from exc

    @app.delete("/api/entities/{entity}/{row_id}")
    def delete_record(
        entity: str,
        row_id: str,
        _: str = Depends(require_admin),
    ) -> dict[str, str]:
        if entity == "transactions":
            raise HTTPException(status_code=405, detail="Transaction history is read-only")
        table = get_entity_table(entity)
        try:
            with engine.begin() as connection:
                result = connection.execute(
                    table.delete().where(get_primary_key(table, row_id))
                )
                if result.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Record not found")
            return {"status": "deleted"}
        except IntegrityError as exc:
            logger.info("Rejected delete of related %s record", entity)
            raise HTTPException(
                status_code=409,
                detail="This record is referenced by other data and cannot be deleted.",
            ) from exc

    @app.post("/api/transactions", status_code=201)
    def create_transaction(
        payload: TransactionRequest,
        _: str = Depends(require_admin),
    ) -> dict[str, Any]:
        if payload.transaction_type not in {"Deposit", "Withdrawal"}:
            raise HTTPException(
                status_code=422,
                detail="Transaction type must be Deposit or Withdrawal",
            )
        accounts = get_table("accounts")
        transactions = get_table("transactions")
        try:
            with engine.begin() as connection:
                account = connection.execute(
                    select(accounts)
                    .where(accounts.c.account_id == payload.account_id)
                    .with_for_update()
                ).mappings().first()
                if account is None:
                    raise HTTPException(status_code=404, detail="Account not found")
                if account["account_status"] != "Active":
                    raise HTTPException(
                        status_code=409,
                        detail="Only active accounts can make transactions",
                    )

                current_balance = Decimal(str(account["balance"]))
                amount = payload.amount.quantize(Decimal("0.01"))
                if payload.transaction_type == "Withdrawal" and amount > current_balance:
                    raise HTTPException(
                        status_code=409,
                        detail="Insufficient funds for this withdrawal",
                    )
                new_balance = (
                    current_balance + amount
                    if payload.transaction_type == "Deposit"
                    else current_balance - amount
                )
                balance_type = accounts.c.balance.type
                balance_scale = balance_type.scale or 0
                balance_precision = balance_type.precision or 12
                max_balance = (
                    Decimal(10) ** (balance_precision - balance_scale)
                    - Decimal(10) ** (-balance_scale)
                )
                if new_balance > max_balance:
                    raise HTTPException(
                        status_code=409,
                        detail="This transaction exceeds the maximum account balance",
                    )
                result = connection.execute(
                    transactions.insert().values(
                        account_id=payload.account_id,
                        transaction_type=payload.transaction_type,
                        amount=amount,
                        transaction_date=datetime.now(),
                        balance_after=new_balance,
                    )
                )
                connection.execute(
                    update(accounts)
                    .where(accounts.c.account_id == payload.account_id)
                    .values(balance=new_balance)
                )
                transaction_id = result.inserted_primary_key[0]
                row = connection.execute(
                    select(transactions).where(
                        transactions.c.transaction_id == transaction_id
                    )
                ).mappings().one()
            return read_row(row)
        except IntegrityError as exc:
            logger.info("Rejected transaction for account %s", payload.account_id)
            raise HTTPException(
                status_code=409,
                detail="The transaction could not be recorded.",
            ) from exc

    @app.get("/api/dashboard")
    def dashboard(_: str = Depends(require_admin)) -> dict[str, Any]:
        branches = get_table("branches")
        customers = get_table("customers")
        accounts = get_table("accounts")
        transactions = get_table("transactions")
        investments = get_table("investments")
        scores = get_table("cibil_scores")
        try:
            with engine.connect() as connection:
                counts = {
                    entity: connection.scalar(
                        select(func.count()).select_from(get_table(entity))
                    )
                    or 0
                    for entity in ENTITY_TABLES
                }
                summary = {
                    "total_balance": connection.scalar(
                        select(func.coalesce(func.sum(accounts.c.balance), 0))
                    ),
                    "active_accounts": connection.scalar(
                        select(func.count()).select_from(accounts).where(
                            accounts.c.account_status == "Active"
                        )
                    ),
                    "total_invested": connection.scalar(
                        select(func.coalesce(func.sum(investments.c.invested_amount), 0))
                    ),
                    "average_cibil": connection.scalar(
                        select(func.coalesce(func.round(func.avg(scores.c.cibil_score), 0), 0))
                    ),
                    "pending_kyc": connection.scalar(
                        select(func.count()).select_from(customers).where(
                            customers.c.kyc_status == "Pending"
                        )
                    ),
                }
                recent_transactions = [
                    read_row(row)
                    for row in connection.execute(
                        select(
                            transactions.c.transaction_id,
                            transactions.c.transaction_type,
                            transactions.c.amount,
                            transactions.c.transaction_date,
                            transactions.c.balance_after,
                            customers.c.customer_name,
                            accounts.c.account_id,
                        )
                        .join(accounts, accounts.c.account_id == transactions.c.account_id)
                        .join(customers, customers.c.customer_id == accounts.c.customer_id)
                        .order_by(
                            transactions.c.transaction_date.desc(),
                            transactions.c.transaction_id.desc(),
                        )
                        .limit(8)
                    ).mappings()
                ]
                branch_summary = [
                    read_row(row)
                    for row in connection.execute(
                        select(
                            branches.c.branch_id,
                            branches.c.branch_name,
                            func.count(accounts.c.account_id).label("account_count"),
                            func.coalesce(func.sum(accounts.c.balance), 0).label(
                                "total_balance"
                            ),
                            func.coalesce(
                                func.sum(
                                    case(
                                        (accounts.c.account_status == "Active", 1),
                                        else_=0,
                                    )
                                ),
                                0,
                            ).label("active_accounts"),
                        )
                        .outerjoin(accounts, accounts.c.branch_id == branches.c.branch_id)
                        .group_by(branches.c.branch_id, branches.c.branch_name)
                        .order_by(func.sum(accounts.c.balance).desc())
                    ).mappings()
                ]
            return {
                "counts": counts,
                "summary": summary,
                "recent_transactions": recent_transactions,
                "branch_summary": branch_summary,
            }
        except SQLAlchemyError as exc:
            raise_database_error(exc)
        return {}

    @app.get("/api/integrity")
    def integrity_checks(_: str = Depends(require_admin)) -> list[dict[str, Any]]:
        accounts = get_table("accounts")
        customers = get_table("customers")
        branches = get_table("branches")
        transactions = get_table("transactions")
        investments = get_table("investments")
        scores = get_table("cibil_scores")
        employees = get_table("employees")

        latest_transaction = (
            select(
                transactions.c.account_id,
                func.max(transactions.c.transaction_id).label("transaction_id"),
            )
            .group_by(transactions.c.account_id)
            .subquery()
        )
        latest_account_transactions = transactions.join(
            latest_transaction,
            transactions.c.transaction_id == latest_transaction.c.transaction_id,
        )

        checks = [
            (
                "Accounts without a customer",
                select(func.count())
                .select_from(accounts.outerjoin(
                    customers, accounts.c.customer_id == customers.c.customer_id
                ))
                .where(customers.c.customer_id.is_(None)),
            ),
            (
                "Accounts without a branch",
                select(func.count())
                .select_from(accounts.outerjoin(
                    branches, accounts.c.branch_id == branches.c.branch_id
                ))
                .where(branches.c.branch_id.is_(None)),
            ),
            (
                "Employees without a branch",
                select(func.count())
                .select_from(employees.outerjoin(
                    branches, employees.c.branch_id == branches.c.branch_id
                ))
                .where(branches.c.branch_id.is_(None)),
            ),
            (
                "Investments without a customer",
                select(func.count())
                .select_from(investments.outerjoin(
                    customers, investments.c.customer_id == customers.c.customer_id
                ))
                .where(customers.c.customer_id.is_(None)),
            ),
            (
                "Investments without an account",
                select(func.count())
                .select_from(investments.outerjoin(
                    accounts, investments.c.account_id == accounts.c.account_id
                ))
                .where(accounts.c.account_id.is_(None)),
            ),
            (
                "Credit scores outside the valid range",
                select(func.count()).select_from(scores).where(
                    or_(scores.c.cibil_score < 300, scores.c.cibil_score > 900)
                ),
            ),
            (
                "Account balances out of sync with transaction history",
                select(func.count())
                .select_from(accounts.join(
                    latest_account_transactions,
                    accounts.c.account_id == transactions.c.account_id,
                ))
                .where(accounts.c.balance != transactions.c.balance_after),
            ),
            (
                "Active investments without a matching withdrawal",
                select(func.count())
                .select_from(
                    investments.outerjoin(
                        transactions,
                        and_(
                            investments.c.account_id == transactions.c.account_id,
                            transactions.c.transaction_type == "Withdrawal",
                            transactions.c.amount == investments.c.invested_amount,
                        ),
                    )
                )
                .where(investments.c.investment_status == "Active")
                .where(transactions.c.transaction_id.is_(None)),
            ),
        ]
        try:
            with engine.connect() as connection:
                results = []
                for name, statement in checks:
                    issue_count = connection.scalar(statement) or 0
                    results.append(
                        {
                            "name": name,
                            "issues": issue_count,
                            "status": "passed" if issue_count == 0 else "review",
                        }
                    )
                return results
        except SQLAlchemyError as exc:
            raise_database_error(exc)
        return []

    if FRONTEND_DIST.is_dir():
        assets = FRONTEND_DIST / "assets"
        if assets.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=assets),
                name="frontend-assets",
            )

        @app.get("/{full_path:path}", include_in_schema=False)
        def frontend(full_path: str) -> FileResponse:
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not found")
            requested_file = (FRONTEND_DIST / full_path).resolve()
            if (
                full_path
                and requested_file.is_relative_to(FRONTEND_DIST.resolve())
                and requested_file.is_file()
            ):
                return FileResponse(requested_file)
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
