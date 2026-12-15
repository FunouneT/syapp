import json

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .models import Transaction

EVENTS_DIR = Path(__file__).resolve().parent.parent / "events"

def save_transaction_created_event(transaction: Transaction):

    event = {
        "event_id": str(uuid4()),
        "event_type": "transaction.created",
        "event_version": "1.0",
        "occurred_at": (
            datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        ),
        "producer": "finance-api",
        "payload": {
            "transaction_id": transaction.id,
            "account_id": transaction.account_id,
            "category_id": transaction.category_id,
            "amount": format(transaction.amount, ".2f"),
            "status": transaction.status,
            "date": transaction.date.isoformat(),
        }
    }

    EVENTS_DIR.mkdir(parents=True, exist_ok=True)

    file_path = EVENTS_DIR / f"{event['event_id']}.json"

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            event,
            file,
            ensure_ascii=False,
            indent=4
        )

    return file_path