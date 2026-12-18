from __future__ import annotations

import json
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from urllib import error, parse, request

from analytics.config import ClickHouseSettings
from analytics.etl.lookups import LookupCatalog


def _to_ch_datetime64(value: Any) -> str:
    """Приводит строку/datetime к формату DateTime64(6) в UTC для ClickHouse."""
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    else:
        dt = dt.astimezone(UTC)
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")


class ClickHouseWriter:
    def __init__(self, settings: ClickHouseSettings, timeout_sec: float = 15.0) -> None:
        self._settings = settings
        self._timeout_sec = timeout_sec

    def execute(self, sql: str, payload: bytes | None = None) -> str:
        params: dict[str, str] = {
            "database": self._settings.database,
            "user": self._settings.username,
        }
        if self._settings.password:
            params["password"] = self._settings.password

        if payload is not None:
            params["query"] = sql
            body = payload
        else:
            body = sql.encode("utf-8")

        url = f"http://{self._settings.host}:{self._settings.port}/?{parse.urlencode(params)}"
        req = request.Request(url=url, data=body, method="POST")
        if payload is not None:
            req.add_header("Content-Type", "application/octet-stream")

        try:
            with request.urlopen(req, timeout=self._timeout_sec) as resp:
                return resp.read().decode("utf-8")
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(
                f"ClickHouse HTTP {exc.code} при запросе [{sql}]: {details}"
            ) from exc

    def insert_rows(self, table: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        body = (
            "\n".join(json.dumps(r, ensure_ascii=False, default=str) for r in rows)
            + "\n"
        ).encode("utf-8")
        self.execute(f"INSERT INTO {table} FORMAT JSONEachRow", payload=body)

    def fetch_states_for_dates(self, dates: set[str]) -> list[dict[str, Any]]:
        if not dates:
            return []
        in_clause = ", ".join(f"'{d}'" for d in sorted(dates))
        query = f"""
        SELECT
            transaction_id,
            argMax(account_id, last_occurred_at) AS account_id,
            argMax(category_id, last_occurred_at) AS category_id,
            argMax(amount, last_occurred_at) AS amount,
            argMax(operation_date, last_occurred_at) AS actual_operation_date,
            argMax(status, last_occurred_at) AS status,
            argMax(is_deleted, last_occurred_at) AS is_deleted
        FROM {self._settings.database}.transactions_state
        WHERE operation_date IN ({in_clause})
        GROUP BY transaction_id
        FORMAT JSONEachRow
        """
        raw = self.execute(query).strip()
        if not raw:
            return []
        return [json.loads(line) for line in raw.splitlines() if line.strip()]

    def recalculate_daily_stats(self, dates: set[str], catalog: LookupCatalog) -> None:
        if not dates:
            return

        in_clause = ", ".join(f"'{d}'" for d in sorted(dates))
        self.execute(
            f"ALTER TABLE {self._settings.database}.{self._settings.table} "
            f"DELETE WHERE date IN ({in_clause}) SETTINGS mutations_sync = 1"
        )

        states = self.fetch_states_for_dates(dates)
        grouped: dict[tuple[str, str, str, str], tuple[int, Decimal]] = defaultdict(
            lambda: (0, Decimal("0.00"))
        )

        for row in states:
            if int(row.get("is_deleted", 0)) == 1:
                continue
            if str(row.get("status", "")).lower() == "cancelled":
                continue

            acc_id = int(row["account_id"])
            cat_id = int(row["category_id"])
            if acc_id not in catalog.accounts or cat_id not in catalog.categories:
                continue

            acc_name = catalog.accounts[acc_id].account_name
            cat = catalog.categories[cat_id]
            direction = (
                cat.category_type
                if cat.category_type in {"income", "expense"}
                else ("income" if Decimal(str(row["amount"])) >= 0 else "expense")
            )
            amount = abs(Decimal(str(row["amount"])))
            op_date = str(row["actual_operation_date"])[:10]

            key = (op_date, acc_name, cat.category_name, direction)
            cnt, total = grouped[key]
            grouped[key] = (cnt + 1, total + amount)

        rows_to_insert = [
            {
                "date": k_date,
                "account_name": k_acc,
                "category_name": k_cat,
                "direction": k_dir,
                "tx_count": cnt,
                "total_amount": f"{total:.2f}",
            }
            for (k_date, k_acc, k_cat, k_dir), (cnt, total) in sorted(grouped.items())
        ]
        self.insert_rows(
            f"{self._settings.database}.{self._settings.table}", rows_to_insert
        )

    def apply_events(
        self, events: list[dict[str, Any]], catalog: LookupCatalog
    ) -> None:
        if not events:
            return

        state_rows: list[dict[str, Any]] = []
        affected_dates: set[str] = set()

        for ev in events:
            op_date = str(ev["date"])[:10]
            affected_dates.add(op_date)
            state_rows.append(
                {
                    "transaction_id": int(ev["transaction_id"]),
                    "account_id": int(ev["account_id"]),
                    "category_id": int(ev["category_id"]),
                    "amount": f"{Decimal(str(ev['amount'])):.2f}",
                    "operation_date": op_date,
                    "status": str(ev["status"]),
                    "is_deleted": 1 if bool(ev["is_deleted"]) else 0,
                    "last_event_id": str(ev["event_id"]),
                    "last_event_type": str(ev["event_type"]),
                    "last_occurred_at": _to_ch_datetime64(ev["occurred_at"]),
                }
            )

        self.insert_rows(f"{self._settings.database}.transactions_state", state_rows)
        self.recalculate_daily_stats(affected_dates, catalog)
