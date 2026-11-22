from io import BytesIO
from fastapi import APIRouter, BackgroundTasks, Depends, Response
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..email_service import queue_change_notice
from ..models import Budget, Expense, Income, Notification, Report, User
from ..schemas import ReportCreate, ReportOut
from .transactions import month_bounds


router = APIRouter(prefix="/reports", tags=["reports"])
PDF_MEDIA_TYPE = "application/pdf"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def safe_excel_text(value: str) -> str:
    value = str(value)
    return f"'{value}" if value.startswith(("=", "+", "-", "@")) else value


def monthly_data(db: Session, user_id: int, month: str):
    start, end = month_bounds(month)
    incomes = list(db.scalars(select(Income).where(
        Income.user_id == user_id, Income.date >= start, Income.date <= end,
    ).order_by(Income.date, Income.id)).all())
    expenses = list(db.scalars(select(Expense).where(
        Expense.user_id == user_id, Expense.date >= start, Expense.date <= end,
    ).order_by(Expense.date, Expense.id)).all())
    budgets = list(db.scalars(select(Budget).where(
        Budget.user_id == user_id, Budget.month == month,
    ).order_by(Budget.category)).all())
    return incomes, expenses, budgets


def pdf_report(user_name: str, month: str, incomes: list[Income], expenses: list[Expense], budgets: list[Budget]) -> bytes:
    stream = BytesIO()
    page_width, page_height = letter
    pdf = canvas.Canvas(stream, pagesize=letter)
    navy = colors.HexColor("#242741")
    purple = colors.HexColor("#625EEA")
    y = page_height - 52

    def text(value: str) -> str:
        return str(value).encode("ascii", "replace").decode("ascii")[:100]

    def heading(label: str):
        nonlocal y
        if y < 70:
            pdf.showPage()
            y = page_height - 52
        pdf.setFillColor(navy)
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(48, y, text(label))
        y -= 19

    def line(label: str, value: str, bold: bool = False):
        nonlocal y
        if y < 55:
            pdf.showPage()
            y = page_height - 52
        pdf.setFillColor(navy)
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", 9)
        pdf.drawString(52, y, text(label))
        pdf.drawRightString(page_width - 48, y, text(value))
        y -= 16

    income_total = sum((row.amount for row in incomes), 0)
    expense_total = sum((row.amount for row in expenses), 0)
    budget_total = sum((row.amount for row in budgets), 0)
    pdf.setFillColor(purple)
    pdf.roundRect(42, page_height - 126, page_width - 84, 61, 10, fill=1, stroke=0)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(57, page_height - 91, "BudgetBuddy monthly report")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(57, page_height - 110, f"{text(user_name)}  |  {month}")
    y = page_height - 155
    heading("Monthly summary")
    line("Income", f"{income_total:,.2f}")
    line("Expenses", f"{expense_total:,.2f}")
    line("Savings (income minus expenses)", f"{income_total - expense_total:,.2f}", True)
    line("Planned category budgets", f"{budget_total:,.2f}")
    heading("Expense breakdown")
    if expenses:
        for item in expenses:
            line(f"{item.date.isoformat()}  |  {item.description}  |  {item.category}", f"{item.amount:,.2f}")
    else:
        line("No expenses recorded this month", "-")
    heading("Income entries")
    if incomes:
        for item in incomes:
            line(f"{item.date.isoformat()}  |  {item.source}  |  {item.category}", f"{item.amount:,.2f}")
    else:
        line("No income recorded this month", "-")
    heading("Category budgets")
    if budgets:
        expense_by_category: dict[str, float] = {}
        for item in expenses:
            expense_by_category[item.category] = expense_by_category.get(item.category, 0) + float(item.amount)
        for item in budgets:
            spent = expense_by_category.get(item.category, 0)
            line(f"{item.category}  |  spent {spent:,.2f}", f"limit {item.amount:,.2f}")
    else:
        line("No category budgets set for this month", "-")
    pdf.save()
    return stream.getvalue()


def xlsx_report(user_name: str, month: str, incomes: list[Income], expenses: list[Expense], budgets: list[Budget]) -> bytes:
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    income_total = sum((row.amount for row in incomes), 0)
    expense_total = sum((row.amount for row in expenses), 0)
    budget_total = sum((row.amount for row in budgets), 0)
    summary.append(["BudgetBuddy monthly report"])
    summary.append(["Account", safe_excel_text(user_name)])
    summary.append(["Month", month])
    summary.append([])
    summary.append(["Metric", "Amount"])
    for cell in summary[5]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="242741")
    for label, amount in [
        ("Income", income_total),
        ("Expenses", expense_total),
        ("Savings", income_total - expense_total),
        ("Planned category budgets", budget_total),
    ]:
        summary.append([label, float(amount)])
    summary.column_dimensions["A"].width = 31
    summary.column_dimensions["B"].width = 22
    for row in summary.iter_rows(min_row=6, min_col=2, max_col=2):
        row[0].number_format = "#,##0.00"
    summary.freeze_panes = "A6"

    transactions = workbook.create_sheet("Transactions")
    transactions.append(["Type", "Date", "Details", "Category", "Amount"])
    for cell in transactions[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="242741")
    combined = [("Income", item.date, item.source, item.category, item.amount) for item in incomes]
    combined += [("Expense", item.date, item.description, item.category, item.amount) for item in expenses]
    for kind, entry_date, details, category, amount in sorted(combined, key=lambda row: (row[1], row[0])):
        transactions.append([kind, entry_date, safe_excel_text(details), safe_excel_text(category), float(amount)])
    for column, width in {"A": 14, "B": 16, "C": 38, "D": 22, "E": 18}.items():
        transactions.column_dimensions[column].width = width
    transactions.freeze_panes = "A2"
    transactions.auto_filter.ref = transactions.dimensions
    for row in transactions.iter_rows(min_row=2, min_col=5, max_col=5):
        row[0].number_format = "#,##0.00"

    budget_sheet = workbook.create_sheet("Budgets")
    budget_sheet.append(["Category", "Planned", "Spent", "Remaining"])
    for cell in budget_sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="242741")
    expense_by_category: dict[str, float] = {}
    for item in expenses:
        expense_by_category[item.category] = expense_by_category.get(item.category, 0) + float(item.amount)
    for item in budgets:
        planned = float(item.amount)
        spent = expense_by_category.get(item.category, 0)
        budget_sheet.append([safe_excel_text(item.category), planned, spent, planned - spent])
    for column, width in {"A": 24, "B": 18, "C": 18, "D": 18}.items():
        budget_sheet.column_dimensions[column].width = width
    budget_sheet.freeze_panes = "A2"
    for row in budget_sheet.iter_rows(min_row=2, min_col=2, max_col=4):
        for cell in row:
            cell.number_format = "#,##0.00"

    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


@router.get("", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[Report]:
    return list(db.scalars(select(Report).where(Report.user_id == user.id).order_by(Report.generated_at.desc()).limit(30)).all())


@router.post("/generate")
def generate_report(
    payload: ReportCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    incomes, expenses, budgets = monthly_data(db, user.id, payload.month)
    if payload.format == "pdf":
        content = pdf_report(user.full_name, payload.month, incomes, expenses, budgets)
        media_type = PDF_MEDIA_TYPE
    else:
        content = xlsx_report(user.full_name, payload.month, incomes, expenses, budgets)
        media_type = XLSX_MEDIA_TYPE
    db.add(Report(user_id=user.id, month=payload.month, format=payload.format))
    db.add(Notification(
        user_id=user.id,
        kind="report_ready",
        title=f"Your {payload.month} report is ready",
        message=f"Your {payload.format.upper()} monthly summary has been generated and downloaded.",
    ))
    db.commit()
    queue_change_notice(
        background_tasks, user.email, user.full_name, "monthly report generated",
        f"A {payload.format.upper()} report for {payload.month} was generated.",
    )
    filename = f"budgetbuddy-report-{payload.month}.{payload.format}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


