from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

EventType = Literal[
    "transaction.created",
    "transaction.updated",
    "transaction.status_changed",
    "transaction.deleted",
]
TxStatus = Literal["pending", "completed", "cancelled"]
TxDirection = Literal["income", "expense"]


class TransactionPayload(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    transaction_id: int = Field(gt=0)
    account_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    amount: Decimal = Field(gt=Decimal("0.00"), max_digits=14, decimal_places=2)
    status: TxStatus
    date: date
    is_deleted: bool = Field(default=False, alias="is deleted")

    @model_validator(mode="before")
    @classmethod
    def normalize_payload(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        cleaned: dict[str, Any] = dict(data)
        raw_amount: Any = cleaned.get("amount")
        if isinstance(raw_amount, float):
            raise ValueError( # noqa: TRY004 - Pydantic v2 expects ValueError/AssertionError in @model_validator(mode="before")
                "amount должен передаваться строкой или Decimal, а не float"
            )
        if "is deleted" in cleaned and "is_deleted" not in cleaned:
            cleaned["is_deleted"] = cleaned["is deleted"]
        return cleaned


class TransactionEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: UUID
    event_type: EventType
    event_version: str = Field(min_length=1, max_length=16)
    occurred_at: datetime
    producer: str = Field(min_length=1, max_length=64)
    payload: TransactionPayload

    @model_validator(mode="after")
    def validate_lifecycle_rules(self) -> TransactionEvent:
        if self.event_type == "transaction.deleted":
            self.payload.is_deleted = True
        return self
