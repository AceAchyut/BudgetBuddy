from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


EXPENSE_CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Entertainment", "Miscellaneous"]
INCOME_CATEGORIES = ["Pocket Money", "Scholarship", "Freelance", "Other"]
CURRENCIES = ["INR", "USD", "EUR", "GBP"]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: Literal["student", "premium", "admin"]


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    monthly_income: Decimal | None = None
    currency: str = "INR"


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if email.count("@") != 1 or "." not in email.split("@")[-1] or " " in email:
            raise ValueError("Enter a valid email address.")
        return email

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return " ".join(value.split())


class LoginIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def passwords_must_differ(self):
        if self.current_password == self.new_password:
            raise ValueError("Choose a new password that differs from your current password.")
        return self


class ProfileUpdate(BaseModel):
    monthly_income: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    currency: str = "INR"

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        currency = value.upper()
        if currency not in CURRENCIES:
            raise ValueError("Choose INR, USD, EUR, or GBP.")
        return currency


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=120)
    category: str
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    date: date

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in EXPENSE_CATEGORIES:
            raise ValueError("Choose a supported expense category.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Add a short description.")
        return cleaned


class IncomeIn(BaseModel):
    source: str = Field(min_length=1, max_length=80)
    category: str
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    date: date

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in INCOME_CATEGORIES:
            raise ValueError("Choose a supported income category.")
        return value

    @field_validator("source")
    @classmethod
    def clean_source(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Add a short source.")
        return cleaned


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str | None = None
    source: str | None = None
    category: str
    amount: Decimal
    date: date


class BudgetIn(BaseModel):
    category: str
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in EXPENSE_CATEGORIES:
            raise ValueError("Choose a supported expense category.")
        return value


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    month: str
    amount: Decimal


class CategoryTotal(BaseModel):
    category: str
    amount: Decimal


class SummaryOut(BaseModel):
    month: str
    income: Decimal
    expenses: Decimal
    budget: Decimal
    remaining_budget: Decimal
    saved: Decimal
    category_totals: list[CategoryTotal]
    budgets: list[BudgetOut]


class GoalIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    target_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    deadline: date | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Give your goal a name.")
        return cleaned


class GoalContributionIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class GoalOut(BaseModel):
    id: int
    name: str
    target_amount: Decimal
    current_amount: Decimal
    deadline: date | None
    progress_percent: float
    remaining_amount: Decimal
    is_completed: bool
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    message: str
    read_at: datetime | None
    created_at: datetime


class NotificationListOut(BaseModel):
    items: list[NotificationOut]
    unread_count: int


class MonthlyTrend(BaseModel):
    month: str
    income: Decimal
    expenses: Decimal
    savings: Decimal


class AnalyticsOut(BaseModel):
    end_month: str
    month_count: int
    monthly_trends: list[MonthlyTrend]
    category_totals: list[CategoryTotal]
    total_income: Decimal
    total_expenses: Decimal
    average_monthly_expenses: Decimal
    average_monthly_savings: Decimal
    top_category: str | None


class ReportCreate(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    format: Literal["pdf", "xlsx"]


class ReportOut(BaseModel):
    id: int
    month: str
    format: Literal["pdf", "xlsx"]
    generated_at: datetime

