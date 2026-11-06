from sqlalchemy import MetaData, Table, create_engine

from .config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
)
metadata = MetaData()

ENTITY_TABLES = {
    "branches": "BRANCH",
    "employees": "EMPLOYEE",
    "customers": "CUSTOMER",
    "accounts": "ACCOUNT",
    "transactions": "TRANSACTION",
    "investments": "INVESTMENT",
    "cibil_scores": "CIBIL_SCORE",
}


def get_table(entity: str) -> Table:
    table_name = ENTITY_TABLES.get(entity)
    if table_name is None:
        raise KeyError(entity)

    if table_name not in metadata.tables:
        Table(table_name, metadata, autoload_with=engine)
    return metadata.tables[table_name]
