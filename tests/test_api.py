from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from syapp.models import Account, Category, Transaction


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "app": "syapp"}


def test_create_account_category_and_transaction_flow(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_events: list[int] = []
    monkeypatch.setattr(
        "syapp.views.save_transaction_created_event",
        lambda tx: captured_events.append(tx.id),
    )

    acc_resp = client.post(
        "/accounts",
        data={"name": "  Дебетовая карта  ", "balance": "1000.00"},
        follow_redirects=False,
    )
    assert acc_resp.status_code == 303

    cat_resp = client.post(
        "/categories",
        data={"name": "Продукты", "type": "expense"},
        follow_redirects=False,
    )
    assert cat_resp.status_code == 303

    account = db_session.scalar(
        select(Account).where(Account.name == "Дебетовая карта")
    )
    category = db_session.scalar(select(Category).where(Category.name == "Продукты"))
    assert account is not None
    assert category is not None

    tx_resp = client.post(
        "/transactions",
        data={
            "account_id": str(account.id),
            "category_id": str(category.id),
            "amount": "250.50",
            "status": "completed",
            "date": date.today().isoformat(),
        },
        follow_redirects=False,
    )
    assert tx_resp.status_code == 303

    db_session.expire_all()
    updated_account = db_session.get(Account, account.id)
    assert updated_account is not None
    assert updated_account.balance == Decimal("749.50")
    assert len(captured_events) == 1

    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert "Дебетовая карта" in index_resp.text


def test_pending_transaction_keeps_account_balance(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "syapp.views.save_transaction_created_event",
        lambda tx: None,
    )

    account = Account(name="Накопления", balance=Decimal("500.00"))
    category = Category(name="Премия", type="income")
    db_session.add_all([account, category])
    db_session.commit()

    response = client.post(
        "/transactions",
        data={
            "account_id": str(account.id),
            "category_id": str(category.id),
            "amount": "300.00",
            "status": "pending",
            "date": date.today().isoformat(),
        },
        follow_redirects=False,
    )
    assert response.status_code == 303

    db_session.expire_all()
    saved_account = db_session.get(Account, account.id)
    saved_tx = db_session.scalar(select(Transaction))
    assert saved_account is not None
    assert saved_account.balance == Decimal("500.00")
    assert saved_tx is not None
    assert saved_tx.status == "pending"


def test_validation_and_not_found_errors(client: TestClient) -> None:
    missing_name_resp = client.post("/accounts", data={"balance": "100.00"})
    assert missing_name_resp.status_code == 422

    bad_tx_resp = client.post(
        "/transactions",
        data={"account_id": "1", "category_id": "1", "amount": "неверно"},
    )
    assert bad_tx_resp.status_code == 422

    not_found_resp = client.get("/unknown-route")
    assert not_found_resp.status_code == 404


def test_db_check_constraint_rejects_non_positive_amount(
    db_session: Session,
) -> None:
    account = Account(name="Наличные", balance=Decimal("100.00"))
    category = Category(name="Еда", type="expense")
    db_session.add_all([account, category])
    db_session.commit()

    invalid_tx = Transaction(
        account_id=account.id,
        category_id=category.id,
        amount=Decimal("-10.00"),
        status="completed",
        date=date.today(),
    )
    db_session.add(invalid_tx)

    with pytest.raises(IntegrityError):
        db_session.commit()
