from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..alerts import add_goal_milestones
from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import queue_change_notice
from ..models import SavingsGoal, User
from ..schemas import GoalContributionIn, GoalIn, GoalOut


router = APIRouter(prefix="/goals", tags=["savings goals"])


def goal_output(goal: SavingsGoal) -> GoalOut:
    target = Decimal(str(goal.target_amount))
    saved = Decimal(str(goal.current_amount))
    progress = min(float(saved / target * 100), 100.0) if target else 0.0
    return GoalOut(
        id=goal.id,
        name=goal.name,
        target_amount=target,
        current_amount=saved,
        deadline=goal.deadline,
        progress_percent=round(progress, 1),
        remaining_amount=max(target - saved, Decimal("0")),
        is_completed=saved >= target,
        created_at=goal.created_at,
    )


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[GoalOut]:
    goals = db.scalars(select(SavingsGoal).where(SavingsGoal.user_id == user.id).order_by(SavingsGoal.created_at.desc())).all()
    return [goal_output(goal) for goal in goals]


@router.post("", response_model=GoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: GoalIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> GoalOut:
    goal = SavingsGoal(user_id=user.id, current_amount=Decimal("0"), **payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    queue_change_notice(
        background_tasks, user.email, user.full_name, "savings goal created",
        f"Goal: {goal.name} · target {goal.target_amount:.2f}" + (f" · deadline {goal.deadline.isoformat()}." if goal.deadline else "."),
    )
    return goal_output(goal)


@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(
    goal_id: int,
    payload: GoalIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> GoalOut:
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id))
    if goal is None:
        raise HTTPException(status_code=404, detail="Savings goal not found.")
    changed = any(getattr(goal, key) != value for key, value in payload.model_dump().items())
    for key, value in payload.model_dump().items():
        setattr(goal, key, value)
    db.commit()
    db.refresh(goal)
    if changed:
        queue_change_notice(
            background_tasks, user.email, user.full_name, "savings goal updated",
            f"Goal: {goal.name} · target {goal.target_amount:.2f}" + (f" · deadline {goal.deadline.isoformat()}." if goal.deadline else "."),
        )
    return goal_output(goal)


@router.post("/{goal_id}/contributions", response_model=GoalOut)
def contribute_to_goal(
    goal_id: int,
    payload: GoalContributionIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> GoalOut:
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id))
    if goal is None:
        raise HTTPException(status_code=404, detail="Savings goal not found.")
    previous = Decimal(str(goal.current_amount))
    goal.current_amount = previous + payload.amount
    db.flush()
    add_goal_milestones(db, user.id, goal, previous, goal.current_amount)
    db.commit()
    db.refresh(goal)
    queue_change_notice(
        background_tasks, user.email, user.full_name, "savings goal progress updated",
        f"Added {payload.amount:.2f} to {goal.name}. Progress is now {goal.current_amount:.2f} of {goal.target_amount:.2f}.",
    )
    return goal_output(goal)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id))
    if goal is None:
        raise HTTPException(status_code=404, detail="Savings goal not found.")
    details = f"Removed goal: {goal.name} · saved {goal.current_amount:.2f} of {goal.target_amount:.2f}."
    db.delete(goal)
    db.commit()
    queue_change_notice(background_tasks, user.email, user.full_name, "savings goal deleted", details)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
