CREATE DATABASE IF NOT EXISTS finance_analytics;

CREATE TABLE IF NOT EXISTS finance_analytics.daily_category_stats
(
    date Date,
    category_id String,
    category_name String,
    direction String,
    tx_count UInt64,
    total_amount Decimal(18, 2)
)
ENGINE = MergeTree()
ORDER BY (date, category_id, direction);