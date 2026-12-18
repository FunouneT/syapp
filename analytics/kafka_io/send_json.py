from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from confluent_kafka import Producer

from analytics.config import get_settings


def load_events_file(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return []
    data = json.loads(raw)
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError("Ожидался JSON-массив объектов событий.")
    return data


def send_json_file(
    file_path: Path,
    bootstrap_servers: str,
    topic: str,
) -> int:
    events = load_events_file(file_path)
    if not events:
        return 0

    producer = Producer({"bootstrap.servers": bootstrap_servers})
    for event in events:
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        tx_id = payload.get("transaction_id", event.get("event_id"))
        key = str(tx_id).encode("utf-8") if tx_id is not None else None
        value = json.dumps(event, ensure_ascii=False).encode("utf-8")
        producer.produce(topic=topic, key=key, value=value)
        producer.poll(0)
    producer.flush()
    return len(events)


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        description="Отправка мок-событий из JSON в Kafka."
    )
    parser.add_argument("--file", type=Path, default=settings.sample_events_file)
    parser.add_argument("--topic", default=settings.kafka.topic)
    parser.add_argument("--bootstrap-servers", default=settings.kafka.bootstrap_servers)
    args = parser.parse_args()

    count = send_json_file(args.file, args.bootstrap_servers, args.topic)
    print(f"Отправлено событий: {count} -> {args.topic}")


if __name__ == "__main__":
    main()
