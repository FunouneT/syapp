from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from analytics.clickhouse.pg_lookup import load_lookup_catalog
from analytics.clickhouse.writer import ClickHouseWriter
from analytics.config import get_settings
from analytics.kafka_io.consumer import consume_batches
from analytics.kafka_io.send_json import send_json_file


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="CLI аналитического контура.")
    sub = parser.add_subparsers(dest="command", required=True)

    send_cmd = sub.add_parser("send", help="Отправить JSON-файл событий в Kafka.")
    send_cmd.add_argument("--file", type=Path, default=settings.sample_events_file)
    send_cmd.add_argument("--topic", default=settings.kafka.topic)
    send_cmd.add_argument(
        "--bootstrap-servers", default=settings.kafka.bootstrap_servers
    )

    cons_cmd = sub.add_parser(
        "consume", help="Прочитать батч из Kafka и обновить ClickHouse."
    )
    cons_cmd.add_argument("--accounts-json", type=Path, default=settings.accounts_file)
    cons_cmd.add_argument(
        "--categories-json", type=Path, default=settings.categories_file
    )
    cons_cmd.add_argument(
        "--pg-dsn", default=None, help="DSN PostgreSQL (если справочники брать из БД)."
    )
    cons_cmd.add_argument("--max-batches", type=int, default=settings.max_batches)
    cons_cmd.add_argument(
        "--max-empty-polls", type=int, default=settings.max_empty_polls
    )
    cons_cmd.add_argument(
        "--group-id", default=None, help="Переопределить consumer group id для запуска."
    )

    args = parser.parse_args()

    if args.command == "send":
        sent = send_json_file(args.file, args.bootstrap_servers, args.topic)
        print(f"Отправлено событий: {sent}")
        return

    if args.command == "consume":
        catalog = load_lookup_catalog(
            accounts_json=args.accounts_json,
            categories_json=args.categories_json,
            pg_dsn=args.pg_dsn,
        )
        kafka_cfg = (
            replace(settings.kafka, group_id=args.group_id)
            if args.group_id
            else settings.kafka
        )
        writer = ClickHouseWriter(settings.clickhouse)
        done = consume_batches(
            kafka_cfg=kafka_cfg,
            catalog=catalog,
            writer=writer,
            max_batches=args.max_batches,
            max_empty_polls=args.max_empty_polls,
        )
        print(f"Обработано батчей: {done}")


# Get-Content "analytics\clickhouse\checks.sql" -Raw -Encoding UTF8 |
# docker exec -i finance_clickhouse clickhouse-client
# --user analytics_user --database finance_analytics --multiquery
if __name__ == "__main__":
    main()
