from calendar import monthrange
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Expense, Income, User
from ..schemas import AnalyticsOut, CategoryTotal, MonthlyTrend
from .transactions import month_bounds


router = APIRouter(prefix="/analytics", tags=["analytics"])


def month_sequence(end_month: str, count: int) -> list[str]:
    try:
        year, month_number = (int(part) for part in end_month.split("-"))
        index = year * 12 + month_number - 1
        output = []
        for offset in range(count - 1, -1, -1):
            current = index - offset
            current_year, zero_based_month = divmod(current, 12)
            output.append(f"{current_year:04d}-{zero_based_month + 1:02d}")
        return output
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Month must use YYYY-MM format.")


@router.get("", response_model=AnalyticsOut)
def get_analytics(
    end_month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    months: int = Query(default=6, ge=3, le=12),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalyticsOut:
    selected_months = month_sequence(end_month, months)
    start, _ = month_bounds(selected_months[0])
    _, end = month_bounds(selected_months[-1])
    income_rows = db.scalars(select(Income).where(
        Income.user_id == user.id, Income.date >= start, Income.date <= end,
    )).all()
    expense_rows = db.scalars(select(Expense).where(
        Expense.user_id == user.id, Expense.date >= start, Expense.date <= end,
    )).all()

    income_by_month = {month: Decimal("0") for month in selected_months}
    expenses_by_month = {month: Decimal("0") for month in selected_months}
    category_totals: dict[str, Decimal] = {}
    total_income = Decimal("0")
    total_expenses = Decimal("0")
    for income in income_rows:
        key = income.date.strftime("%Y-%m")
        income_by_month[key] += income.amount
        total_income += income.amount
    for expense in expense_rows:
        key = expense.date.strftime("%Y-%m")
        expenses_by_month[key] += expense.amount
        total_expenses += expense.amount
        if key == end_month:
            category_totals[expense.category] = category_totals.get(expense.category, Decimal("0")) + expense.amount

    trends = [MonthlyTrend(
        month=key,
        income=income_by_month[key],
        expenses=expenses_by_month[key],
        savings=income_by_month[key] - expenses_by_month[key],
    ) for key in selected_months]
    categories = [CategoryTotal(category=key, amount=value) for key, value in sorted(
        category_totals.items(), key=lambda item: item[1], reverse=True,
    )]
    divisor = Decimal(len(selected_months))
    return AnalyticsOut(
        end_month=end_month,
        month_count=months,
        monthly_trends=trends,
        category_totals=categories,
        total_income=total_income,
        total_expenses=total_expenses,
        average_monthly_expenses=total_expenses / divisor,
        average_monthly_savings=(total_income - total_expenses) / divisor,
        top_category=categories[0].category if categories else None,
    )
