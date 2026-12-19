"""Explainable cashflow forecast.

Method (deliberately simple and auditable):
  projected daily net = baseline + trend * days_ahead
where baseline is the mean daily net over the last 90 days of data
(median/trimmed variants collapse here — income arrives on a handful of
lumpy days, and trimming deletes exactly those days) and
trend is a least-squares slope over the same window, capped so a short
history cannot produce absurd projections. Recurring payments are reported
separately so the reader can sanity-check the baseline against known
commitments. This is a planning aid, not a financial prediction.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import timedelta

from .analytics import detect_recurring
from .models import Forecast, ForecastPoint, Transaction

TREND_CAP = 50.0  # SAR/day of drift, max — prevents runaway extrapolation.
LIMITATIONS = [
    "Based only on past statement data; it cannot see upcoming invoices, contracts, or one-off costs.",
    "Averaged baseline smooths seasonality — Ramadan/Eid and annual renewals will not be predicted.",
    "Trend is capped and linear; real cashflow is lumpy, especially client payments.",
    "Categorization errors upstream flow into recurring detection and the baseline.",
]


def forecast(dataset_id: str, transactions: list[Transaction], horizon_days: int = 90) -> Forecast:
    if not transactions:
        raise ValueError("No transactions to forecast from")

    last_date = max(t.date for t in transactions)
    window_start = last_date - timedelta(days=89)

    daily: dict = defaultdict(float)
    for txn in transactions:
        if txn.date >= window_start:
            daily[txn.date] += txn.amount
    days = sorted(daily)
    # Include zero-activity days: silence is also cashflow information.
    all_days = [window_start + timedelta(days=i) for i in range(90)]
    values = [daily.get(d, 0.0) for d in all_days]

    baseline = statistics.mean(values)

    # Least-squares slope of daily net vs time.
    n = len(values)
    mean_x = (n - 1) / 2
    mean_y = sum(values) / n
    denom = sum((x - mean_x) ** 2 for x in range(n))
    slope = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(values)) / denom if denom else 0.0
    trend = max(-TREND_CAP, min(TREND_CAP, slope))

    recurring = detect_recurring(transactions)
    recurring_monthly_net = round(sum(r.average_amount for r in recurring), 2)

    points: list[ForecastPoint] = []
    cumulative = 0.0
    totals: dict[str, float] = {}
    for ahead in range(1, horizon_days + 1):
        projected = baseline + trend * ahead
        cumulative += projected
        if ahead in (30, 60, 90):
            totals[str(ahead)] = round(cumulative, 2)
        if ahead % 7 == 0 or ahead == horizon_days:
            points.append(ForecastPoint(
                date=last_date + timedelta(days=ahead),
                projected_net=round(projected, 2),
                cumulative_net=round(cumulative, 2),
            ))

    return Forecast(
        dataset_id=dataset_id,
        method="Mean daily net (last 90 days) + capped linear trend",
        baseline_daily_net=round(baseline, 2),
        trend_per_day=round(trend, 4),
        recurring_monthly_net=recurring_monthly_net,
        totals=totals,
        points=points,
        limitations=LIMITATIONS,
    )
