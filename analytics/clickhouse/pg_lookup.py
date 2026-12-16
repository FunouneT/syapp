from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import psycopg

from analytics.etl.lookups import AccountRecord, CategoryRecord, LookupCatalog, load_catalog


def _normalize_pg_dsn(database_url: str) -> str:
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def load_lookup_catalog(
    accounts_json: Path,
    categories_json: Path,
    pg_dsn: str | None = None,
) -> LookupCatalog:
    """Загружает справочники из PostgreSQL, если задан pg_dsn, иначе из JSON-файлов."""
    if not pg_dsn:
        return load_catalog(accounts_json, categories_json)

    dsn = _normalize_pg_dsn(pg_dsn)
    accounts: dict[int, AccountRecord] = {}
    categories: dict[int, CategoryRecord] = {}

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, COALESCE(balance, 0) FROM accounts")
            for row_id, name, balance in cur.fetchall():
                acc_id = int(row_id)
                accounts[acc_id] = AccountRecord(
                    account_id=acc_id,
                    account_name=str(name),
                    balance=Decimal(str(balance)),
                )

            cur.execute("SELECT id, name, type FROM categories")
            for row_id, name, cat_type in cur.fetchall():
                cat_id = int(row_id)
                categories[cat_id] = CategoryRecord(
                    category_id=cat_id,
                    category_name=str(name),
                    category_type=str(cat_type),
                )

    return LookupCatalog(accounts=accounts, categories=categories)