from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..alerts import add_goal_deadline_reminders
from ..database import get_db
from ..dependencies import get_current_user
from ..models import Notification, User
from ..schemas import NotificationListOut, NotificationOut


router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListOut)
def list_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> NotificationListOut:
    add_goal_deadline_reminders(db, user.id)
    db.flush()
    items = list(db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(50)
    ).all())
    unread_count = db.scalar(select(func.count(Notification.id)).where(
        Notification.user_id == user.id, Notification.read_at.is_(None),
    )) or 0
    db.commit()
    return NotificationListOut(items=[NotificationOut.model_validate(item) for item in items], unread_count=unread_count)


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Notification:
    item = db.scalar(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    if item is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if item.read_at is None:
        item.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(item)
    return item


@router.post("/read-all", response_model=dict[str, int])
def mark_all_read(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict[str, int]:
    items = db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))).all()
    now = datetime.now(timezone.utc)
    count = 0
    for item in items:
        item.read_at = now
        count += 1
    db.commit()
    return {"updated": count}
