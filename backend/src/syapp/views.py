from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, HTTPException, Form, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse

from syapp.database import get_db
from syapp.models import Account, Category, Transaction
from syapp.events import save_transaction_created_event
from syapp.paths import TEMPLATES_DIR

router = APIRouter()
templates = Jinja2Templates(directory=TEMPLATES_DIR)

VALID_CATEGORY_TYPES = {"income", "expense"}
VALID_STATUSES = {"pending", "completed", "cancelled"}
CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("999999999999.99")

def _effect(category_type: str, amount: Decimal, status: str) -> Decimal:
    if status != "completed":
        return Decimal("0.00")
    return amount if category_type == "income" else -amount


def _get_account_for_update(db: Session, account_id: int) -> Account:
    account = db.scalar(select(Account).where(Account.id == account_id).with_for_update())
    return account

def _normalise_amount(value: Decimal) -> Decimal:
    try:
        amount = Decimal(value).quantize(CENT)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Некорректная сумма") from exc
    if amount <= 0 or amount > MAX_AMOUNT:
        raise HTTPException(status_code=422, detail="Сумма должна быть больше нуля и не превышать 999999999999.99")
    if Decimal(value) != amount:
        raise HTTPException(status_code=422, detail="Допускается не более двух знаков после запятой")
    return amount

@router.get("/", name="index")
def index(
    request: Request,
    db: Session = Depends(get_db),
):
    accounts = db.scalars(select(Account)).all()
    categories = db.scalars(select(Category)).all()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "accounts": accounts,
            "categories": categories,
            "today": date.today(),
        },
    )

@router.post("/accounts", name="create_account")
def create_account(
    name: str = Form(...),
    balance: Decimal = Form(Decimal("0.00")),
    db: Session = Depends(get_db),
):
    name = name.strip()
    db.add(Account(name=name, balance=balance))
    db.commit()

    return RedirectResponse(url="/", status_code=303)

@router.post("/categories", name="create_category")
def create_category(
    name: str = Form(...),
    type: str = Form(...),
    db: Session = Depends(get_db),
):
    name = name.strip()
    db.add(Category(name=name, type=type))
    db.commit()

    return RedirectResponse(url="/", status_code=303)

@router.post("/transactions", name="create_transaction")
def create_transaction(
    account_id: int = Form(...),
    category_id: int = Form(...),
    amount: Decimal = Form(...),
    status: str = Form("completed"),
    transaction_date: date = Form(..., alias="date"),
    db: Session = Depends(get_db),
):
    category = db.get(Category, category_id)
    account = _get_account_for_update(db, account_id)
    transaction = Transaction(
        account_id=account_id,
        category_id=category_id,
        amount=amount,
        status=status,
        date=transaction_date,
    )
    account.balance += _effect(category.type, amount, status)
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    save_transaction_created_event(transaction)

    return RedirectResponse(url="/", status_code=303)