-- 1. Сумма и количество операций по категориям и направлениям за период
SELECT
    direction,
    category_id,
    category_name,
    sum(tx_count) AS total_tx_count,
    sum(total_amount) AS total_amount
FROM finance_analytics.daily_category_stats
WHERE date BETWEEN toDate('2026-12-01') AND toDate('2026-12-31')
GROUP BY
    direction,
    category_id,
    category_name
ORDER BY
    direction,
    total_amount DESC;

-- 2. Динамика по дням (доходы, расходы и чистый баланс за день)
SELECT
    date,
    sumIf(total_amount, direction = 'income') AS income_amount,
    sumIf(total_amount, direction = 'expense') AS expense_amount,
    sumIf(total_amount, direction = 'income') - sumIf(total_amount, direction = 'expense') AS net_amount
FROM finance_analytics.daily_category_stats
GROUP BY date
ORDER BY date;

-- 3. Доля каждой категории расходов в общих расходах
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
    category_name
ORDER BY category_expense DESC;