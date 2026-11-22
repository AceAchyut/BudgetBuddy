from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import queue_change_notice
from ..models import Profile, User
from ..schemas import ProfileOut, ProfileUpdate


router = APIRouter(prefix="/profile", tags=["profile"])


@router.put("", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Profile:
    profile = user.profile
    previous_currency = profile.currency if profile else "INR"
    previous_income = profile.monthly_income if profile else None
    changes = []
    if previous_currency != payload.currency:
        changes.append(f"Display currency changed from {previous_currency} to {payload.currency}.")
    if previous_income != payload.monthly_income:
        changes.append("Monthly income estimate was updated.")
    if profile is None:
        profile = Profile(user_id=user.id)
        db.add(profile)
    profile.monthly_income = payload.monthly_income
    profile.currency = payload.currency
    db.commit()
    db.refresh(profile)
    if changes:
        queue_change_notice(
            background_tasks, user.email, user.full_name, "profile preferences updated", " ".join(changes),
        )
    return profile
