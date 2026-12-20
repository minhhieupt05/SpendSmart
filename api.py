"""Server SpendSmart. Chạy: uvicorn api:app --port 8000   (tài liệu: /docs)

Server không lưu dữ liệu: mỗi request tự mang đủ giao dịch cần tính.
"""
import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from categorizer import CATEGORIES, categorize
from csv_import import read_csv
from forecast import Forecaster

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TRANSACTIONS = 20_000

app = FastAPI(title="SpendSmart API")
forecaster = Forecaster()

Category = Literal["food", "transport", "shopping", "rent and bills", "entertainment", "other"]
Money = Field(gt=0, le=10**12, description="Đồng")


def get_today() -> date:
    return datetime.now(timezone(timedelta(hours=7))).date()  # giờ Việt Nam


class NewTransaction(BaseModel):
    date: date
    description: str = Field(min_length=1, max_length=200)
    amount: int = Money
    category: Category | None = None


class Transaction(NewTransaction):
    category: Category
    recognized: bool = True  # False: không nhận ra từ khóa, tạm xếp vào "other"


class Profile(BaseModel):
    monthly_income: int = Money
    monthly_budget: int = Money
    previous_month_spending: int | None = Field(
        None, gt=0, le=10**12, description="Bỏ trống thì cộng từ giao dịch tháng trước")
    gender: Literal["male", "female"]
    age_group: Literal["18-24", "25-34", "35-44", "45+"]
    occupation: Literal["office worker", "student", "business owner", "freelancer", "retired"]
    city: Literal["ho chi minh", "ha noi", "da nang", "other"]
    household: Literal["single", "couple", "family with kids"]
    budget_habit: Literal["active", "none"]


class AnalyzeRequest(BaseModel):
    month: str = Field(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$", examples=["2026-12"])
    profile: Profile
    transactions: list[Transaction] = Field(max_length=MAX_TRANSACTIONS)


class Forecast(BaseModel):
    estimate: int
    low: int
    high: int
    over_probability: float
    outside_training_range: list[str]


class AnalyzeResponse(BaseModel):
    month: str
    total: int
    budget: int
    by_category: dict[str, int]
    previous_month_spending: int | None
    status: Literal["finished", "too_early", "needs_first_half", "needs_previous_month", "ready"]
    forecast: Forecast | None = None


class RowError(BaseModel):
    line: int
    reason: str


class ImportResponse(BaseModel):
    transactions: list[Transaction]
    errors: list[RowError]


def classify(item: dict) -> Transaction:
    if item.get("category"):
        return Transaction(**item)
    found = categorize(item["description"])
    return Transaction(**{**item, "category": found or "other"}, recognized=found is not None)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/transactions/classify")
def classify_transaction(item: NewTransaction) -> Transaction:
    """Phân loại một khoản chi nhập tay."""
    return classify(item.model_dump())


@app.post("/transactions/import")
def import_transactions(file: UploadFile, today: date = Depends(get_today)) -> ImportResponse:
    """Đọc CSV (date, description, amount, category) và phân loại từng dòng."""
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "File lớn hơn 5 MB.")
    try:
        rows, errors = read_csv(content, today)
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    if len(rows) > MAX_TRANSACTIONS:
        raise HTTPException(413, f"File có hơn {MAX_TRANSACTIONS} giao dịch.")
    return ImportResponse(transactions=[classify(r) for r in rows], errors=errors)


@app.post("/analyze")
def analyze(request: AnalyzeRequest, today: date = Depends(get_today)) -> AnalyzeResponse:
    """Tổng hợp chi tiêu của tháng và ước tính khả năng vượt ngân sách."""
    profile = request.profile
    year, month = map(int, request.month.split("-"))
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    previous_end = first_day - timedelta(days=1)

    past = [t for t in request.transactions if t.date <= today]
    current = [t for t in past if first_day <= t.date <= last_day]
    total = sum(t.amount for t in current)
    by_category = {c: sum(t.amount for t in current if t.category == c) for c in CATEGORIES}
    previous = profile.previous_month_spending or sum(
        t.amount for t in past if (t.date.year, t.date.month) == (previous_end.year, previous_end.month)
    ) or None
    first_half = sum(t.amount for t in current if t.date.day <= 15)

    result = None
    if last_day < today:
        status = "finished"
    elif today < first_day.replace(day=15):
        status = "too_early"
    elif not first_half:
        status = "needs_first_half"
    elif not previous:
        status = "needs_previous_month"
    else:
        status = "ready"
        result = forecaster.predict({
            "gender": profile.gender, "age group": profile.age_group,
            "occupation": profile.occupation, "city": profile.city,
            "household": profile.household, "budget habit": profile.budget_habit,
            "month": month, "monthly income": profile.monthly_income,
            "previous month spending": previous, "monthly budget": profile.monthly_budget,
            "spent first 15 days": first_half,
        }, spent=total, budget=profile.monthly_budget)

    return AnalyzeResponse(
        month=request.month, total=total, budget=profile.monthly_budget, by_category=by_category,
        previous_month_spending=previous, status=status, forecast=result)
