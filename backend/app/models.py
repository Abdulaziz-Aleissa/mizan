"""Pydantic models shared across the Mizan API."""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class Transaction(BaseModel):
    id: int
    date: date
    description: str
    amount: float = Field(description="Signed amount in SAR: positive = money in, negative = money out")
    category: str
    confidence: float = Field(ge=0.0, le=1.0)
    categorization_source: str = Field(description="'rule', 'model', or 'fallback'")


class UploadResponse(BaseModel):
    dataset_id: str
    transaction_count: int
    date_from: Optional[date]
    date_to: Optional[date]
    skipped_rows: int


class CategoryTotal(BaseModel):
    category: str
    total: float
    count: int
    share_of_expenses: float


class MonthlyPoint(BaseModel):
    month: str  # YYYY-MM
    income: float
    expenses: float
    net: float


class RecurringPayment(BaseModel):
    description: str
    category: str
    occurrences: int
    average_amount: float
    median_interval_days: float
    last_seen: date
    next_expected: Optional[date]


class Summary(BaseModel):
    dataset_id: str
    transaction_count: int
    total_income: float
    total_expenses: float
    net: float
    average_monthly_net: float
    top_expense_categories: list[CategoryTotal]
    monthly: list[MonthlyPoint]
    recurring: list[RecurringPayment]


class ForecastPoint(BaseModel):
    date: date
    projected_net: float
    cumulative_net: float


class Forecast(BaseModel):
    dataset_id: str
    method: str
    baseline_daily_net: float
    trend_per_day: float
    recurring_monthly_net: float
    totals: dict[str, float]  # {"30": ..., "60": ..., "90": ...}
    points: list[ForecastPoint]
    limitations: list[str]


class Anomaly(BaseModel):
    type: str  # "possible_duplicate" | "unusually_large"
    severity: str  # "low" | "medium" | "high"
    reason: str
    transaction: Transaction
    related_transaction_id: Optional[int] = None
