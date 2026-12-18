from decimal import Decimal

import numpy as np

from syapp.models import Account, Category
from syapp.views import _effect


def test_effect_completed_income_and_expense() -> None:
    incomes = np.array([1500.0, 2500.5, 999.5], dtype=np.float64)
    expenses = np.array([450.0, 1200.0, 350.0], dtype=np.float64)

    income_deltas = np.array(
        [float(_effect("income", Decimal(str(val)), "completed")) for val in incomes],
        dtype=np.float64,
    )
    expense_deltas = np.array(
        [float(_effect("expense", Decimal(str(val)), "completed")) for val in expenses],
        dtype=np.float64,
    )

    assert np.isclose(income_deltas.sum(), 5000.0)
    assert np.isclose(expense_deltas.sum(), -2000.0)
    assert np.isclose(income_deltas.sum() + expense_deltas.sum(), 3000.0)


def test_effect_non_completed_statuses_do_not_change_balance() -> None:
    amounts = np.array([100.0, 500.0, 1250.75], dtype=np.float64)

    for status in ("pending", "cancelled"):
        deltas = np.array(
            [float(_effect("expense", Decimal(str(val)), status)) for val in amounts],
            dtype=np.float64,
        )
        assert np.all(deltas == 0.0)


def test_model_representations() -> None:
    account = Account(id=1, name="Основная карта", balance=Decimal("1200.00"))
    category = Category(id=2, name="Зарплата", type="income")

    assert "Основная карта" in repr(account)
    assert "Зарплата" in repr(category)
    assert "income" in repr(category)
