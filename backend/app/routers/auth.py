import logging
import smtplib
from html import escape

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import EmailConfigurationError, queue_change_notice, send_email
from ..models import Profile, User
from ..schemas import AuthResponse, LoginIn, PasswordChangeIn, ProfileOut, RegisterIn, UserOut
from ..security import create_access_token, hash_password, verify_password


router = APIRouter(prefix="/auth", tags=["authentication"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AuthResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    user = User(full_name=payload.full_name, email=payload.email, password_hash=hash_password(payload.password))
    user.profile = Profile(currency="INR")
    db.add(user)
    db.commit()
    db.refresh(user)
    queue_change_notice(background_tasks, user.email, user.full_name, "new account created", "Your BudgetBuddy account was created.")
    return AuthResponse(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect.")
    return AuthResponse(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> dict:
    profile = ProfileOut.model_validate(user.profile) if user.profile else ProfileOut()
    return {"user": UserOut.model_validate(user), "profile": profile}


@router.post("/change-password")
def change_password(
    payload: PasswordChangeIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, str]:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    queue_change_notice(
        background_tasks, user.email, user.full_name, "password changed",
        "Your account password was changed successfully.",
    )
    return {"message": "Your password was changed."}


@router.post("/test-email")
def send_test_email(user: User = Depends(get_current_user)) -> dict[str, bool]:
    try:
        send_email(
            user.email,
            "BudgetBuddy SMTP test",
            f"Hello {user.full_name},\n\nYour BudgetBuddy SMTP settings are working. Account change notifications can now reach this address.\n\nBudgetBuddy",
            f"<p>Hello {escape(user.full_name)},</p><p>Your BudgetBuddy SMTP settings are working. Account change notifications can now reach this address.</p><p>BudgetBuddy</p>",
        )
    except EmailConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        logger.exception("SMTP test email failed for the current account: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the test email. Check the SMTP host, port, and credentials.",
        ) from exc
    return {"sent": True}
