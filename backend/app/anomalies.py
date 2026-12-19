"""Anomaly detection: possible duplicates and unusually large transactions."""

from __future__ import annotations

import statistics
from collections import defaultdict

from .analytics import _normalize_description
from .models import Anomaly, Transaction

LARGE_MULTIPLIER = 3.0
LARGE_MIN_SAR = 1_000.0


def detect_anomalies(transactions: list[Transaction]) -> list[Anomaly]:
    anomalies: list[Anomaly] = []

    # Same normalized description + amount within 3 days = possible duplicate.
    seen: dict[tuple[str, float], Transaction] = {}
    for txn in sorted(transactions, key=lambda t: t.date):
        key = (_normalize_description(txn.description), txn.amount)
        previous = seen.get(key)
        if previous is not None and (txn.date - previous.date).days <= 3 and txn.amount < 0:
            anomalies.append(Anomaly(
                type="possible_duplicate",
                severity="medium",
                reason=(
                    f"Same description and amount as transaction #{previous.id} "
                    f"on {previous.date.isoformat()}, within 3 days."
                ),
                transaction=txn,
                related_transaction_id=previous.id,
            ))
        seen[key] = txn

    # Expenses far above their category's median size.
    by_category: dict[str, list[Transaction]] = defaultdict(list)
    for txn in transactions:
        if txn.amount < 0:
            by_category[txn.category].append(txn)
    for category, group in by_category.items():
        if len(group) < 4:
            continue
        median_abs = statistics.median(abs(t.amount) for t in group)
        for txn in group:
            if abs(txn.amount) >= max(LARGE_MULTIPLIER * median_abs, LARGE_MIN_SAR) and abs(txn.amount) > median_abs:
                ratio = abs(txn.amount) / median_abs if median_abs else 0
                anomalies.append(Anomaly(
                    type="unusually_large",
                    severity="high" if ratio >= 6 else "medium",
                    reason=(
                        f"{abs(txn.amount):,.2f} SAR is {ratio:.1f}x the median "
                        f"{category} expense ({median_abs:,.2f} SAR)."
                    ),
                    transaction=txn,
                ))

    return sorted(anomalies, key=lambda a: a.transaction.date, reverse=True)
