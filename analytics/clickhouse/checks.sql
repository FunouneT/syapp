-- 1. Актуальные состояния транзакций по transaction_id
SELECT
    transaction_id,
    argMax(account_id, last_occurred_at) AS account_id,
    argMax(category_id, last_occurred_at) AS category_id,
    argMax(amount, last_occurred_at) AS amount,
    argMax(operation_date, last_occurred_at) AS operation_date,
    argMax(status, last_occurred_at) AS status,
    argMax(is_deleted, last_occurred_at) AS is_deleted,
    argMax(last_event_id, last_occurred_at) AS last_event_id,
    argMax(last_event_type, last_occurred_at) AS last_event_type,
    max(last_occurred_at) AS max_occurred_at
FROM (
    SELECT
        transaction_id,
        account_id,
        category_id,
        amount,
        operation_date,
        status,
        is_deleted,
        last_event_id,
        last_event_type,
        last_occurred_at
    FROM finance_analytics.transactions_state
)
GROUP BY transaction_id
ORDER BY transaction_id
FORMAT PrettyCompact;

-- 2. Витрина дневной статистики (account_name и category_name без ID)
SELECT
    date,
    account_name,
    category_name,
    direction,
    tx_count,
    total_amount
FROM finance_analytics.daily_category_stats
ORDER BY date, account_name, category_name, direction
FORMAT PrettyCompact;

-- 3. Представление v_account_summary
SELECT *
FROM finance_analytics.v_account_summary
ORDER BY account_name, direction
FORMAT PrettyCompact;

-- 4. Представление v_daily_cashflow
SELECT *
FROM finance_analytics.v_daily_cashflow
ORDER BY date
FORMAT PrettyCompact;

-- 5. Представление v_expense_shares
SELECT *
FROM finance_analytics.v_expense_shares
ORDER BY account_name, category_name
FORMAT PrettyCompact;
