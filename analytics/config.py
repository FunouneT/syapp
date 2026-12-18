from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent
MOCKS_DIR: Path = BASE_DIR / "mocks"


@dataclass(frozen=True)
class KafkaSettings:
    bootstrap_servers: str = field(
        default_factory=lambda: os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    )
    topic: str = field(
        default_factory=lambda: os.getenv(
            "KAFKA_TRANSACTIONS_TOPIC", "finance.transactions.v1"
        )
    )
    dlq_topic: str = field(
        default_factory=lambda: os.getenv(
            "KAFKA_DLQ_TOPIC", "finance.transactions.dlq.v1"
        )
    )
    group_id: str = field(
        default_factory=lambda: os.getenv(
            "KAFKA_CONSUMER_GROUP", "finance-analytics-consumer"
        )
    )
    poll_timeout_sec: float = field(
        default_factory=lambda: float(os.getenv("KAFKA_POLL_TIMEOUT_SEC", "1.0"))
    )
    max_batch_messages: int = field(
        default_factory=lambda: int(os.getenv("KAFKA_MAX_BATCH_MESSAGES", "500"))
    )


@dataclass(frozen=True)
class ClickHouseSettings:
    host: str = field(default_factory=lambda: os.getenv("CLICKHOUSE_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("CLICKHOUSE_PORT", "8123")))
    username: str = field(
        default_factory=lambda: os.getenv("CLICKHOUSE_USER", "analytics_user")
    )
    password: str = field(default_factory=lambda: os.getenv("CLICKHOUSE_PASSWORD", ""))
    database: str = field(
        default_factory=lambda: os.getenv("CLICKHOUSE_DATABASE", "finance_analytics")
    )
    table: str = field(
        default_factory=lambda: os.getenv(
            "CLICKHOUSE_STATS_TABLE", "daily_category_stats"
        )
    )


@dataclass(frozen=True)
class PipelineSettings:
    kafka: KafkaSettings = field(default_factory=KafkaSettings)
    clickhouse: ClickHouseSettings = field(default_factory=ClickHouseSettings)
    accounts_file: Path = field(
        default_factory=lambda: Path(
            os.getenv("ACCOUNTS_MOCK_PATH", str(MOCKS_DIR / "accounts.json"))
        )
    )
    categories_file: Path = field(
        default_factory=lambda: Path(
            os.getenv("CATEGORIES_MOCK_PATH", str(MOCKS_DIR / "categories.json"))
        )
    )
    sample_events_file: Path = field(
        default_factory=lambda: Path(
            os.getenv("SAMPLE_EVENTS_MOCK_PATH", str(MOCKS_DIR / "sample_events.json"))
        )
    )
    max_batches: int = field(
        default_factory=lambda: int(os.getenv("ANALYTICS_MAX_BATCHES", "1"))
    )
    max_empty_polls: int = field(
        default_factory=lambda: int(os.getenv("ANALYTICS_MAX_EMPTY_POLLS", "20"))
    )


def get_settings() -> PipelineSettings:
    return PipelineSettings()
