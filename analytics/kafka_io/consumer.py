from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from confluent_kafka import Consumer, KafkaError, Message, Producer

from analytics.clickhouse.writer import ClickHouseWriter
from analytics.config import KafkaSettings
from analytics.etl.lookups import LookupCatalog
from analytics.schemas.event_contract import TransactionEvent


def _format_ch_datetime(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S.%f")


def parse_and_enrich(raw_bytes: bytes | None, catalog: LookupCatalog) -> dict[str, Any]:
    if raw_bytes is None:
        raise ValueError("Пустое тело сообщения Kafka.")
    data = json.loads(raw_bytes.decode("utf-8"))
    event = TransactionEvent.model_validate(data)

    acc = catalog.get_account(event.payload.account_id)
    cat = catalog.get_category(event.payload.category_id)

    return {
        "event_id": str(event.event_id),
        "event_type": event.event_type,
        "occurred_at": _format_ch_datetime(event.occurred_at),
        "transaction_id": event.payload.transaction_id,
        "account_id": event.payload.account_id,
        "account_name": acc.account_name,
        "category_id": event.payload.category_id,
        "category_name": cat.category_name,
        "direction": cat.category_type,
        "amount": event.payload.amount,
        "status": event.payload.status,
        "date": event.payload.date.isoformat(),
        "is_deleted": event.payload.is_deleted,
    }


def consume_batches(
    kafka_cfg: KafkaSettings,
    catalog: LookupCatalog,
    writer: ClickHouseWriter,
    max_batches: int = 1,
    max_empty_polls: int = 5,
) -> int:
    consumer = Consumer(
        {
            "bootstrap.servers": kafka_cfg.bootstrap_servers,
            "group.id": kafka_cfg.group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    dlq_producer = Producer({"bootstrap.servers": kafka_cfg.bootstrap_servers})

    batches_done = 0
    empty_polls = 0

    try:
        consumer.subscribe([kafka_cfg.topic])
        while batches_done < max_batches:
            batch: list[Message] = []
            while len(batch) < kafka_cfg.max_batch_messages:
                msg = consumer.poll(timeout=kafka_cfg.poll_timeout_sec)
                if msg is None:
                    empty_polls += 1
                    if batch or empty_polls >= max_empty_polls:
                        break
                    continue

                err = msg.error()
                if err is not None:
                    if err.code() == KafkaError._PARTITION_EOF:
                        continue
                    raise RuntimeError(f"Ошибка Kafka consumer: {err}")

                empty_polls = 0
                batch.append(msg)

            if not batch:
                if empty_polls >= max_empty_polls:
                    break
                continue

            valid_items: list[dict[str, Any]] = []
            for msg in batch:
                try:
                    valid_items.append(parse_and_enrich(msg.value(), catalog))
                except Exception as exc: # noqa: BLE001 - route malformed/invalid events to DLQ
                    dlq_body = json.dumps(
                        {
                            "error": str(exc),
                            "raw": (msg.value() or b"").decode(
                                "utf-8", errors="replace"
                            ),
                        },
                        ensure_ascii=False,
                    ).encode("utf-8")
                    dlq_producer.produce(
                        topic=kafka_cfg.dlq_topic, key=msg.key(), value=dlq_body
                    )
                    dlq_producer.poll(0)

            dlq_producer.flush()
            if valid_items:
                writer.apply_events(valid_items, catalog)

            consumer.commit(asynchronous=False)
            batches_done += 1
    finally:
        dlq_producer.flush()
        consumer.close()

    return batches_done
