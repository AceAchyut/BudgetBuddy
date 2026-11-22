from calendar import monthrange
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..alerts import refresh_budget_alerts
from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import queue_change_notice
from ..models import Expense, Income, User
from ..schemas import ExpenseIn, IncomeIn, TransactionOut


router = APIRouter(tags=["transactions"])


def month_bounds(month: str) -> tuple[date, date]:
    try:
        year, month_number = (int(part) for part in month.split("-"))
        if month_number < 1 or month_number > 12:
            raise ValueError
        last_day = monthrange(year, month_number)[1]
        return date(year, month_number, 1), date(year, month_number, last_day)
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Month must use YYYY-MM format.")


@router.get("/expenses", response_model=list[TransactionOut])
def list_expenses(
    month: str | None = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Expense]:
    query = select(Expense).where(Expense.user_id == user.id)
    if month:
        start, end = month_bounds(month)
        query = query.where(Expense.date >= start, Expense.date <= end)
    return list(db.scalars(query.order_by(Expense.date.desc(), Expense.id.desc()).limit(200)).all())


@router.post("/expenses", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Expense:
    expense = Expense(user_id=user.id, **payload.model_dump())
    db.add(expense)
    db.flush()
    refresh_budget_alerts(db, user.id, expense.date.strftime("%Y-%m"), expense.category)
    db.commit()
    db.refresh(expense)
    queue_change_notice(
        background_tasks, user.email, user.full_name, "expense added",
        f"Expense: {expense.description} · {expense.category} · {expense.amount:.2f} · {expense.date.isoformat()}.",
    )
    return expense


@router.put("/expenses/{expense_id}", response_model=TransactionOut)
def update_expense(
    expense_id: int,
    payload: ExpenseIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Expense:
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found.")
    previous_month = expense.date.strftime("%Y-%m")
    previous_category = expense.category
    changed = any(getattr(expense, key) != value for key, value in payload.model_dump().items())
    for key, value in payload.model_dump().items():
        setattr(expense, key, value)
    db.flush()
    refresh_budget_alerts(db, user.id, previous_month, previous_category)
    refresh_budget_alerts(db, user.id, expense.date.strftime("%Y-%m"), expense.category)
    db.commit()
    db.refresh(expense)
    if changed:
        queue_change_notice(
            background_tasks, user.email, user.full_name, "expense updated",
            f"Expense: {expense.description} · {expense.category} · {expense.amount:.2f} · {expense.date.isoformat()}.",
        )
    return expense


@router.delete("/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found.")
    month = expense.date.strftime("%Y-%m")
    category = expense.category
    details = f"Deleted expense: {expense.description} · {category} · {expense.amount:.2f} · {expense.date.isoformat()}."
    db.delete(expense)
    db.flush()
    refresh_budget_alerts(db, user.id, month, category)
    db.commit()
    queue_change_notice(background_tasks, user.email, user.full_name, "expense deleted", details)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/incomes", response_model=list[TransactionOut])
def list_incomes(
    month: str | None = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Income]:
    query = select(Income).where(Income.user_id == user.id)
    if month:
        start, end = month_bounds(month)
        query = query.where(Income.date >= start, Income.date <= end)
    return list(db.scalars(query.order_by(Income.date.desc(), Income.id.desc()).limit(200)).all())


@router.post("/incomes", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_income(
    payload: IncomeIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Income:
    income = Income(user_id=user.id, **payload.model_dump())
    db.add(income)
    db.commit()
    db.refresh(income)
    queue_change_notice(
        background_tasks, user.email, user.full_name, "income added",
        f"Income: {income.source} · {income.category} · {income.amount:.2f} · {income.date.isoformat()}.",
    )
    return income


@router.put("/incomes/{income_id}", response_model=TransactionOut)
def update_income(
    income_id: int,
    payload: IncomeIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Income:
    income = db.scalar(select(Income).where(Income.id == income_id, Income.user_id == user.id))
    if income is None:
        raise HTTPException(status_code=404, detail="Income entry not found.")
    changed = any(getattr(income, key) != value for key, value in payload.model_dump().items())
    for key, value in payload.model_dump().items():
        setattr(income, key, value)
    db.commit()
    db.refresh(income)
    if changed:
        queue_change_notice(
            background_tasks, user.email, user.full_name, "income updated",
            f"Income: {income.source} · {income.category} · {income.amount:.2f} · {income.date.isoformat()}.",
        )
    return income


@router.delete("/incomes/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(
    income_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    income = db.scalar(select(Income).where(Income.id == income_id, Income.user_id == user.id))
    if income is None:
        raise HTTPException(status_code=404, detail="Income entry not found.")
    details = f"Deleted income: {income.source} · {income.category} · {income.amount:.2f} · {income.date.isoformat()}."
    db.delete(income)
    db.commit()
    queue_change_notice(background_tasks, user.email, user.full_name, "income deleted", details)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
