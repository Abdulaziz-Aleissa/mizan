"""Summary analytics and recurring-payment detection."""

from __future__ import annotations

import re
import statistics
from collections import defaultdict
from datetime import timedelta

from .models import CategoryTotal, MonthlyPoint, RecurringPayment, Summary, Transaction


def _normalize_description(description: str) -> str:
    text = re.sub(r"\d+", "#", description.lower())
    return re.sub(r"\s+", " ", text).strip()


def detect_recurring(transactions: list[Transaction]) -> list[RecurringPayment]:
    """Group by normalized description; recurring = 3+ hits on a steady cadence."""
    groups: dict[str, list[Transaction]] = defaultdict(list)
    for txn in transactions:
        groups[_normalize_description(txn.description)].append(txn)

    recurring: list[RecurringPayment] = []
    for group in groups.values():
        if len(group) < 3:
            continue
        group.sort(key=lambda t: t.date)
        intervals = [(b.date - a.date).days for a, b in zip(group, group[1:])]
        median_interval = statistics.median(intervals)
        if not (20 <= median_interval <= 40):
            continue
        amounts = [t.amount for t in group]
        recurring.append(RecurringPayment(
            description=group[-1].description,
            category=group[-1].category,
            occurrences=len(group),
            average_amount=round(statistics.mean(amounts), 2),
            median_interval_days=float(median_interval),
            last_seen=group[-1].date,
            next_expected=group[-1].date + timedelta(days=int(round(median_interval))),
        ))
    return sorted(recurring, key=lambda r: abs(r.average_amount), reverse=True)


def summarize(dataset_id: str, transactions: list[Transaction]) -> Summary:
    income = sum(t.amount for t in transactions if t.amount > 0)
    expenses = -sum(t.amount for t in transactions if t.amount < 0)

    by_category: dict[str, list[Transaction]] = defaultdict(list)
    for txn in transactions:
        if txn.amount < 0:
            by_category[txn.category].append(txn)
    top = sorted(
        (
            CategoryTotal(
                category=category,
                total=round(-sum(t.amount for t in group), 2),
                count=len(group),
                share_of_expenses=round(-sum(t.amount for t in group) / expenses, 4) if expenses else 0.0,
            )
            for category, group in by_category.items()
        ),
        key=lambda c: c.total,
        reverse=True,
    )[:6]

    by_month: dict[str, list[Transaction]] = defaultdict(list)
    for txn in transactions:
        by_month[txn.date.strftime("%Y-%m")].append(txn)
    monthly = [
        MonthlyPoint(
            month=month,
            income=round(sum(t.amount for t in group if t.amount > 0), 2),
            expenses=round(-sum(t.amount for t in group if t.amount < 0), 2),
            net=round(sum(t.amount for t in group), 2),
        )
        for month, group in sorted(by_month.items())
    ]

    return Summary(
        dataset_id=dataset_id,
        transaction_count=len(transactions),
        total_income=round(income, 2),
        total_expenses=round(expenses, 2),
        net=round(income - expenses, 2),
        average_monthly_net=round(sum(m.net for m in monthly) / len(monthly), 2) if monthly else 0.0,
        top_expense_categories=top,
        monthly=monthly,
        recurring=detect_recurring(transactions),
    )
