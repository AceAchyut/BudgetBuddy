from calendar import month_name, monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Budget, Expense, Notification, SavingsGoal


BUDGET_ALERT_KINDS = ("budget_near_limit", "budget_exceeded")


def refresh_budget_alerts(db: Session, user_id: int, month: str, category: str | None = None) -> None:
    query = select(Budget).where(Budget.user_id == user_id, Budget.month == month)
    if category:
        query = query.where(Budget.category == category)
    year, month_number = (int(part) for part in month.split("-"))
    label = f"{month_name[month_number]} {year}"
    start_date = date(year, month_number, 1)
    end_date = date(year, month_number, monthrange(year, month_number)[1])

    for budget in db.scalars(query).all():
        spent = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.user_id == user_id,
            Expense.category == budget.category,
            Expense.date >= start_date,
            Expense.date <= end_date,
        )) or Decimal("0")
        ratio = Decimal(str(spent)) / budget.amount if budget.amount else Decimal("0")
        title_key = f"{budget.category} budget for {label}"
        current = list(db.scalars(select(Notification).where(
            Notification.user_id == user_id,
            Notification.title == title_key,
            Notification.kind.in_(BUDGET_ALERT_KINDS),
            Notification.read_at.is_(None),
        )).all())

        if ratio >= 1:
            desired_kind = "budget_exceeded"
            title = title_key
            message = f"Your {budget.category} spending has reached or passed its {label} budget."
        elif ratio >= Decimal("0.8"):
            desired_kind = "budget_near_limit"
            title = title_key
            message = f"You've used at least 80% of your {budget.category} budget for {label}."
        else:
            desired_kind = None
            title = ""
            message = ""

        if desired_kind and any(item.kind == desired_kind for item in current):
            continue
        for item in current:
            db.delete(item)
        if desired_kind:
            db.add(Notification(user_id=user_id, kind=desired_kind, title=title, message=message))


def clear_budget_alerts(db: Session, user_id: int, month: str, category: str) -> None:
    year, month_number = (int(part) for part in month.split("-"))
    title_key = f"{category} budget for {month_name[month_number]} {year}"
    for item in db.scalars(select(Notification).where(
        Notification.user_id == user_id,
        Notification.title == title_key,
        Notification.kind.in_(BUDGET_ALERT_KINDS),
        Notification.read_at.is_(None),
    )).all():
        db.delete(item)


def add_goal_milestones(
    db: Session,
    user_id: int,
    goal: SavingsGoal,
    previous_amount: Decimal,
    current_amount: Decimal,
) -> None:
    target = goal.target_amount
    if target <= 0:
        return
    previous_percent = previous_amount / target * 100
    current_percent = current_amount / target * 100
    for milestone in (25, 50, 75, 100):
        if previous_percent < milestone <= current_percent:
            completed = milestone == 100
            title = f"Goal completed: {goal.name}" if completed else f"{milestone}% there: {goal.name}"
            message = (
                f"You've reached the target for {goal.name}. Nice work making a plan and sticking with it."
                if completed else f"Your {goal.name} savings goal has reached {milestone}% of its target."
            )
            exists = db.scalar(select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.kind == ("goal_completed" if completed else "goal_milestone"),
                Notification.title == title,
            ))
            if not exists:
                db.add(Notification(
                    user_id=user_id,
                    kind="goal_completed" if completed else "goal_milestone",
                    title=title,
                    message=message,
                ))


def add_goal_deadline_reminders(db: Session, user_id: int) -> None:
    today = date.today()
    goals = db.scalars(select(SavingsGoal).where(
        SavingsGoal.user_id == user_id,
        SavingsGoal.deadline.is_not(None),
        SavingsGoal.current_amount < SavingsGoal.target_amount,
    )).all()
    for goal in goals:
        days_left = (goal.deadline - today).days
        if not 0 <= days_left <= 7:
            continue
        title = f"A gentle reminder for {goal.name}"
        exists = db.scalar(select(Notification.id).where(
            Notification.user_id == user_id,
            Notification.kind == "goal_reminder",
            Notification.title == title,
        ))
        if not exists:
            message = (
                f"Your target date for {goal.name} is today. Check in with the plan you made."
                if days_left == 0 else f"Your target date for {goal.name} is in {days_left} days. Every step still counts."
            )
            db.add(Notification(user_id=user_id, kind="goal_reminder", title=title, message=message))
