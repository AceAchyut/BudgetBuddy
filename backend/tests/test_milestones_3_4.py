from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db


@pytest.fixture
def client(monkeypatch):
    # Keep the suite isolated even when a developer has real SMTP settings locally.
    monkeypatch.setenv("SMTP_HOST", "")
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def override_get_db():
        with TestSession() as db:
            yield db

    monkeypatch.setattr(main, "engine", test_engine)
    main.app.dependency_overrides[get_db] = override_get_db
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.dependency_overrides.clear()
    test_engine.dispose()


def register(client: TestClient, email: str = "student@example.com") -> dict:
    response = client.post("/api/auth/register", json={
        "full_name": "Test Student",
        "email": email,
        "password": "A-Strong-Test-Password-42",
    })
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_goal_contributions_and_completion_notifications(client: TestClient):
    auth = register(client)
    created = client.post("/api/goals", headers=auth, json={
        "name": "New laptop",
        "target_amount": 1000,
        "deadline": "2027-03-01",
    })
    assert created.status_code == 201
    goal_id = created.json()["id"]

    quarter = client.post(f"/api/goals/{goal_id}/contributions", headers=auth, json={"amount": 250})
    assert quarter.status_code == 200
    assert quarter.json()["progress_percent"] == 25

    complete = client.post(f"/api/goals/{goal_id}/contributions", headers=auth, json={"amount": 750})
    assert complete.json()["is_completed"] is True
    assert Decimal(complete.json()["remaining_amount"]) == Decimal("0")

    notifications = client.get("/api/notifications", headers=auth).json()
    kinds = [item["kind"] for item in notifications["items"]]
    assert kinds.count("goal_milestone") == 3
    assert kinds.count("goal_completed") == 1
    assert notifications["unread_count"] == 4

    marked = client.post("/api/notifications/read-all", headers=auth)
    assert marked.json() == {"updated": 4}
    assert client.get("/api/notifications", headers=auth).json()["unread_count"] == 0


def test_budget_alerts_update_and_user_scoping(client: TestClient):
    owner = register(client, "owner@example.com")
    other = register(client, "other@example.com")
    client.post("/api/budgets", headers=owner, json={"month": "2026-11", "category": "Food", "amount": 1000})

    near = client.post("/api/expenses", headers=owner, json={
        "description": "Food shopping", "category": "Food", "amount": 820, "date": "2026-11-04",
    })
    assert near.status_code == 201
    first = client.get("/api/notifications", headers=owner).json()
    assert first["unread_count"] == 1
    assert first["items"][0]["kind"] == "budget_near_limit"

    overspend = client.post("/api/expenses", headers=owner, json={
        "description": "More groceries", "category": "Food", "amount": 200, "date": "2026-11-05",
    })
    second = client.get("/api/notifications", headers=owner).json()
    assert second["unread_count"] == 1
    assert second["items"][0]["kind"] == "budget_exceeded"

    assert client.get("/api/expenses?month=2026-11", headers=other).json() == []
    assert client.get("/api/notifications", headers=other).json()["unread_count"] == 0
    assert client.delete(f"/api/expenses/{overspend.json()['id']}", headers=owner).status_code == 204
    after_delete = client.get("/api/notifications", headers=owner).json()
    assert after_delete["items"][0]["kind"] == "budget_near_limit"


def test_analytics_and_pdf_excel_exports(client: TestClient):
    auth = register(client)
    client.post("/api/incomes", headers=auth, json={
        "source": "Scholarship", "category": "Scholarship", "amount": 2500, "date": "2026-11-03",
    })
    client.post("/api/expenses", headers=auth, json={
        "description": "Books", "category": "Education", "amount": 400, "date": "2026-11-04",
    })
    client.post("/api/expenses", headers=auth, json={
        "description": "Bus pass", "category": "Travel", "amount": 100, "date": "2026-11-05",
    })

    analytics = client.get("/api/analytics?months=3&end_month=2026-11", headers=auth)
    assert analytics.status_code == 200
    data = analytics.json()
    assert [item["month"] for item in data["monthly_trends"]] == ["2026-09", "2026-10", "2026-11"]
    assert Decimal(data["total_income"]) == Decimal("2500.00")
    assert Decimal(data["total_expenses"]) == Decimal("500.00")
    assert data["top_category"] == "Education"

    pdf = client.post("/api/reports/generate", headers=auth, json={"month": "2026-11", "format": "pdf"})
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content.startswith(b"%PDF-")

    excel = client.post("/api/reports/generate", headers=auth, json={"month": "2026-11", "format": "xlsx"})
    assert excel.status_code == 200
    assert "spreadsheetml.sheet" in excel.headers["content-type"]
    assert excel.content.startswith(b"PK\x03\x04")
    assert len(client.get("/api/reports", headers=auth).json()) == 2


def test_validation_and_unauthenticated_access(client: TestClient):
    assert client.get("/api/goals").status_code == 401
    auth = register(client)
    invalid_goal = client.post("/api/goals", headers=auth, json={"name": "x", "target_amount": -1})
    assert invalid_goal.status_code == 422
    invalid_report = client.post("/api/reports/generate", headers=auth, json={"month": "2026-99", "format": "pdf"})
    assert invalid_report.status_code == 422
    invalid_contribution = client.post("/api/goals/1/contributions", headers=auth, json={"amount": 0})
    assert invalid_contribution.status_code == 422


def test_smtp_test_email_and_account_change_notifications(client: TestClient, monkeypatch):
    auth = register(client, "mail-student@example.com")
    monkeypatch.setenv("SMTP_HOST", "mail.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "budgetbuddy@example.test")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only-secret")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "budgetbuddy@example.test")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    monkeypatch.setenv("SMTP_USE_SSL", "false")
    sent_messages = []
    connection_events = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            connection_events.append((host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def ehlo(self):
            connection_events.append("ehlo")

        def starttls(self, context):
            connection_events.append("starttls")

        def login(self, username, password):
            connection_events.append(("login", username, password))

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr("app.email_service.smtplib.SMTP", FakeSMTP)

    test_result = client.post("/api/auth/test-email", headers=auth)
    assert test_result.status_code == 200
    assert test_result.json() == {"sent": True}
    assert sent_messages[0]["Subject"] == "BudgetBuddy SMTP test"
    assert sent_messages[0]["To"] == "mail-student@example.com"
    assert "starttls" in connection_events
    assert ("login", "budgetbuddy@example.test", "test-only-secret") in connection_events

    profile_change = client.put("/api/profile", headers=auth, json={"monthly_income": 8500, "currency": "USD"})
    assert profile_change.status_code == 200
    password_change = client.post("/api/auth/change-password", headers=auth, json={
        "current_password": "A-Strong-Test-Password-42",
        "new_password": "A-New-Strong-Password-43",
    })
    assert password_change.status_code == 200
    assert client.post("/api/auth/login", json={
        "email": "mail-student@example.com", "password": "A-New-Strong-Password-43",
    }).status_code == 200
    expense = client.post("/api/expenses", headers=auth, json={
        "description": "Books", "category": "Education", "amount": 300, "date": "2026-11-20",
    })
    assert expense.status_code == 201
    expense_id = expense.json()["id"]
    assert client.put(f"/api/expenses/{expense_id}", headers=auth, json={
        "description": "Textbooks", "category": "Education", "amount": 350, "date": "2026-11-20",
    }).status_code == 200
    assert client.delete(f"/api/expenses/{expense_id}", headers=auth).status_code == 204

    income = client.post("/api/incomes", headers=auth, json={
        "source": "Pocket money", "category": "Pocket Money", "amount": 1000, "date": "2026-11-20",
    })
    assert income.status_code == 201
    income_id = income.json()["id"]
    assert client.put(f"/api/incomes/{income_id}", headers=auth, json={
        "source": "Monthly pocket money", "category": "Pocket Money", "amount": 1500, "date": "2026-11-20",
    }).status_code == 200
    assert client.delete(f"/api/incomes/{income_id}", headers=auth).status_code == 204

    budget = client.post("/api/budgets", headers=auth, json={"month": "2026-11", "category": "Food", "amount": 700})
    assert budget.status_code == 200
    budget_id = budget.json()["id"]
    assert client.post("/api/budgets", headers=auth, json={"month": "2026-11", "category": "Food", "amount": 800}).status_code == 200
    assert client.delete(f"/api/budgets/{budget_id}", headers=auth).status_code == 204

    goal = client.post("/api/goals", headers=auth, json={"name": "Laptop", "target_amount": 2000})
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    assert client.put(f"/api/goals/{goal_id}", headers=auth, json={"name": "Laptop fund", "target_amount": 2500}).status_code == 200
    assert client.post(f"/api/goals/{goal_id}/contributions", headers=auth, json={"amount": 250}).status_code == 200
    assert client.delete(f"/api/goals/{goal_id}", headers=auth).status_code == 204

    report = client.post("/api/reports/generate", headers=auth, json={"month": "2026-11", "format": "pdf"})
    assert report.status_code == 200

    new_account = client.post("/api/auth/register", json={
        "full_name": "Another Student", "email": "another-mail@example.com", "password": "A-Strong-Test-Password-44",
    })
    assert new_account.status_code == 201

    subjects = [message["Subject"] for message in sent_messages]
    assert subjects[1:] == [
        "BudgetBuddy account update: profile preferences updated",
        "BudgetBuddy account update: password changed",
        "BudgetBuddy account update: expense added",
        "BudgetBuddy account update: expense updated",
        "BudgetBuddy account update: expense deleted",
        "BudgetBuddy account update: income added",
        "BudgetBuddy account update: income updated",
        "BudgetBuddy account update: income deleted",
        "BudgetBuddy account update: budget created",
        "BudgetBuddy account update: budget updated",
        "BudgetBuddy account update: budget deleted",
        "BudgetBuddy account update: savings goal created",
        "BudgetBuddy account update: savings goal updated",
        "BudgetBuddy account update: savings goal progress updated",
        "BudgetBuddy account update: savings goal deleted",
        "BudgetBuddy account update: monthly report generated",
        "BudgetBuddy account update: new account created",
    ]


def test_smtp_test_endpoint_explains_missing_configuration(client: TestClient, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "")
    auth = register(client)
    response = client.post("/api/auth/test-email", headers=auth)
    assert response.status_code == 503
    assert "SMTP_HOST" in response.json()["detail"]
