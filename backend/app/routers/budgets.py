from datetime import date
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..alerts import clear_budget_alerts, refresh_budget_alerts
from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import queue_change_notice
from ..models import Budget, Expense, Income, User
from ..schemas import BudgetIn, BudgetOut, CategoryTotal, SummaryOut
from .transactions import month_bounds


router = APIRouter(tags=["budgets and overview"])


@router.get("/budgets", response_model=list[BudgetOut])
def list_budgets(
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Budget]:
    query = select(Budget).where(Budget.user_id == user.id, Budget.month == month).order_by(Budget.category)
    return list(db.scalars(query).all())


@router.post("/budgets", response_model=BudgetOut, status_code=status.HTTP_200_OK)
def save_budget(
    payload: BudgetIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Budget:
    budget = db.scalar(select(Budget).where(
        Budget.user_id == user.id,
        Budget.month == payload.month,
        Budget.category == payload.category,
    ))
    is_new = budget is None
    changed = is_new or budget.amount != payload.amount
    if is_new:
        budget = Budget(user_id=user.id, **payload.model_dump())
        db.add(budget)
    else:
        budget.amount = payload.amount
    db.flush()
    refresh_budget_alerts(db, user.id, payload.month, payload.category)
    db.commit()
    db.refresh(budget)
    if changed:
        event = "budget created" if is_new else "budget updated"
        queue_change_notice(
            background_tasks, user.email, user.full_name, event,
            f"{payload.category} budget for {payload.month} is now {payload.amount:.2f}.",
        )
    return budget


@router.delete("/budgets/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    budget = db.scalar(select(Budget).where(Budget.id == budget_id, Budget.user_id == user.id))
    if budget is None:
        raise HTTPException(status_code=404, detail="Budget not found.")
    details = f"Removed {budget.category} budget for {budget.month} (limit {budget.amount:.2f})."
    clear_budget_alerts(db, user.id, budget.month, budget.category)
    db.delete(budget)
    db.commit()
    queue_change_notice(background_tasks, user.email, user.full_name, "budget deleted", details)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/summary", response_model=SummaryOut)
def get_summary(
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SummaryOut:
    start, end = month_bounds(month)
    income = db.scalar(select(func.coalesce(func.sum(Income.amount), 0)).where(
        Income.user_id == user.id, Income.date >= start, Income.date <= end,
    )) or Decimal("0")
    expenses = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.user_id == user.id, Expense.date >= start, Expense.date <= end,
    )) or Decimal("0")
    category_rows = db.execute(
        select(Expense.category, func.sum(Expense.amount))
        .where(Expense.user_id == user.id, Expense.date >= start, Expense.date <= end)
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
    ).all()
    budgets = list(db.scalars(select(Budget).where(Budget.user_id == user.id, Budget.month == month).order_by(Budget.category)).all())
    budget_total = sum((item.amount for item in budgets), Decimal("0"))
    expense_total = Decimal(str(expenses))
    income_total = Decimal(str(income))
    return SummaryOut(
        month=month,
        income=income_total,
        expenses=expense_total,
        budget=budget_total,
        remaining_budget=budget_total - expense_total,
        saved=income_total - expense_total,
        category_totals=[CategoryTotal(category=row[0], amount=Decimal(str(row[1]))) for row in category_rows],
        budgets=budgets,
    )
