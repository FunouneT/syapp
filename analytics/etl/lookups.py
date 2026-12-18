from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AccountRecord:
    account_id: int
    account_name: str
    balance: Decimal


@dataclass(frozen=True)
class CategoryRecord:
    category_id: int
    category_name: str
    category_type: str


@dataclass(frozen=True)
class LookupCatalog:
    accounts: dict[int, AccountRecord]
    categories: dict[int, CategoryRecord]

    def get_account(self, account_id: int) -> AccountRecord:
        if account_id not in self.accounts:
            raise KeyError(f"Неизвестный account_id: {account_id}")
        return self.accounts[account_id]

    def get_category(
        self,
        category_id: int,
        expected_type: str | None = None,
    ) -> CategoryRecord:
        if category_id not in self.categories:
            raise KeyError(f"Неизвестный category_id: {category_id}")
        category: CategoryRecord = self.categories[category_id]
        if expected_type is not None and category.category_type != expected_type:
            raise ValueError(
                f"Несовпадение type для категории {category_id}: "
                f"ожидалось '{expected_type}', в справочнике '{category.category_type}'"
            )
        return category


def load_catalog(accounts_path: Path, categories_path: Path) -> LookupCatalog:
    raw_accounts: list[dict[str, Any]] = json.loads(
        accounts_path.read_text(encoding="utf-8")
    )
    raw_categories: list[dict[str, Any]] = json.loads(
        categories_path.read_text(encoding="utf-8")
    )

    accounts: dict[int, AccountRecord] = {
        int(item["id"]): AccountRecord(
            account_id=int(item["id"]),
            account_name=str(item["name"]),
            balance=Decimal(str(item.get("balance", "0.00"))),
        )
        for item in raw_accounts
    }

    categories: dict[int, CategoryRecord] = {
        int(item["id"]): CategoryRecord(
            category_id=int(item["id"]),
            category_name=str(item["name"]),
            category_type=str(item["type"]),
        )
        for item in raw_categories
    }

    return LookupCatalog(accounts=accounts, categories=categories)
