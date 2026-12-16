CREATE DATABASE IF NOT EXISTS finance_analytics;

CREATE TABLE IF NOT EXISTS finance_analytics.transactions_state
(
    transaction_id UInt64,
    account_id UInt64,
    category_id UInt64,
    amount Decimal(18, 2),
    operation_date Date,
    status LowCardinality(String),
    is_deleted UInt8,
    last_event_id String,
    last_event_type LowCardinality(String),
    last_occurred_at DateTime64(6)
)
ENGINE = ReplacingMergeTree(last_occurred_at)
ORDER BY transaction_id;

CREATE TABLE IF NOT EXISTS finance_analytics.daily_category_stats
(
    date Date,
    account_name String,
    category_name String,
    direction LowCardinality(String),
    tx_count UInt64,
    total_amount Decimal(18, 2)
)
ENGINE = MergeTree
ORDER BY (date, account_name, category_name, direction);

CREATE OR REPLACE VIEW finance_analytics.v_account_summary AS
WITH base_agg AS (
    SELECT
        account_name,
        direction,
        sum(tx_count) AS tx_count,
        sum(total_amount) AS total_amount
    FROM finance_analytics.daily_category_stats
    GROUP BY
        account_name,
        direction
)
SELECT
    account_name,
    direction,
    tx_count,
    total_amount,
    round(total_amount / nullIf(tx_count, 0), 2) AS avg_tx_amount
FROM base_agg;

CREATE OR REPLACE VIEW finance_analytics.v_daily_cashflow AS
SELECT
    date,
    sumIf(total_amount, direction = 'income') AS income_amount,
    sumIf(total_amount, direction = 'expense') AS expense_amount,
    sumIf(total_amount, direction = 'income') - sumIf(total_amount, direction = 'expense') AS net_amount
FROM finance_analytics.daily_category_stats
GROUP BY date;

CREATE OR REPLACE VIEW finance_analytics.v_expense_shares AS
WITH expense_rows AS (
    SELECT
        account_name,
        category_name,
        sum(total_amount) AS expense_amount
    FROM finance_analytics.daily_category_stats
    WHERE direction = 'expense'
    GROUP BY
        account_name,
        category_name
),
total_expenses AS (
    SELECT sum(expense_amount) AS total_expense_amount
    FROM expense_rows
)
SELECT
    e.account_name,
    e.category_name,
    e.expense_amount,
    round(100.0 * e.expense_amount / nullIf(t.total_expense_amount, 0), 2) AS share_pct
FROM expense_rows AS e
CROSS JOIN total_expenses AS t;