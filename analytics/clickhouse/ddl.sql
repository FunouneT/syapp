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

-- 1. Итоги по категориям и направлениям
CREATE OR REPLACE VIEW finance_analytics.v_category_totals AS
SELECT
    date,
    direction,
    category_id,
    category_name,
    sum(tx_count) AS tx_count,
    sum(total_amount) AS total_amount
FROM finance_analytics.daily_category_stats
GROUP BY
    date,
    direction,
    category_id,
    category_name;

-- 2. Дневная динамика доходов, расходов и чистого баланса
CREATE OR REPLACE VIEW finance_analytics.v_daily_cashflow AS
SELECT
    date,
    sumIf(total_amount, direction = 'income') AS income_amount,
    sumIf(total_amount, direction = 'expense') AS expense_amount,
    sumIf(total_amount, direction = 'income') - sumIf(total_amount, direction = 'expense') AS net_amount
FROM finance_analytics.daily_category_stats
GROUP BY date;

-- 3. Доля каждой категории расходов в общих расходах
CREATE OR REPLACE VIEW finance_analytics.v_expense_shares AS
SELECT
    category_id,
    category_name,
    sum(total_amount) AS category_expense,
    round(
        100.0 * sum(total_amount) / nullIf(sum(sum(total_amount)) OVER (), 0),
        2
    ) AS expense_share_pct
FROM finance_analytics.daily_category_stats
WHERE direction = 'expense'
GROUP BY
    category_id,
    category_name;