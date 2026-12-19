from datetime import date, timedelta

from app.analytics import detect_recurring, summarize
from app.anomalies import detect_anomalies
from app.forecast import forecast
from app.models import Transaction


def txn(idx, d, desc, amount, category="Other"):
    return Transaction(id=idx, date=d, description=desc, amount=amount,
                       category=category, confidence=0.95, categorization_source="rule")


def sample() -> list[Transaction]:
    rows = []
    idx = 1
    for month in range(1, 7):
        rows.append(txn(idx, date(2026, month, 2), "إيجار مكتب", -6500, "Rent")); idx += 1
        rows.append(txn(idx, date(2026, month, 10), "Invoice payment", 20000, "Sales Income")); idx += 1
        rows.append(txn(idx, date(2026, month, 15), "وقود", -200, "Transport")); idx += 1
    return rows


def test_summary_math():
    result = summarize("test", sample())
    assert result.total_income == 120000
    assert result.total_expenses == 40200
    assert result.net == 79800
    assert len(result.monthly) == 6
    assert result.monthly[0].net == 13300
    assert result.top_expense_categories[0].category == "Rent"


def test_recurring_detection():
    recurring = detect_recurring(sample())
    descriptions = {r.description for r in recurring}
    assert "إيجار مكتب" in descriptions
    rent = next(r for r in recurring if r.description == "إيجار مكتب")
    assert rent.occurrences == 6
    assert rent.average_amount == -6500


def test_forecast_shape():
    result = forecast("test", sample())
    assert set(result.totals) == {"30", "60", "90"}
    assert result.points[-1].date == date(2026, 6, 15) + timedelta(days=90)
    assert result.limitations  # honest limitations are part of the API


def test_duplicate_detection():
    rows = sample() + [
        txn(100, date(2026, 6, 20), "Adobe subscription", -199, "Software & Subscriptions"),
        txn(101, date(2026, 6, 20), "Adobe subscription", -199, "Software & Subscriptions"),
    ]
    anomalies = detect_anomalies(rows)
    assert any(a.type == "possible_duplicate" for a in anomalies)


def test_unusually_large_detection():
    rows = sample() + [txn(102, date(2026, 6, 21), "شراء أجهزة", -14750, "Transport")]
    anomalies = detect_anomalies(rows)
    large = [a for a in anomalies if a.type == "unusually_large"]
    assert large and large[0].transaction.id == 102
