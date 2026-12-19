"""Dataset storage.

MVP choice: in-memory store keyed by dataset id. Statements are sensitive;
keeping them only in process memory (never on disk) is the safer default for
a demo, and the interface is small enough to swap for SQLite/Postgres later
without touching the API layer. Trade-off: datasets vanish on restart.
"""

from __future__ import annotations

import uuid

from .models import Transaction


class DatasetStore:
    def __init__(self) -> None:
        self._datasets: dict[str, list[Transaction]] = {}

    def add(self, transactions: list[Transaction]) -> str:
        dataset_id = uuid.uuid4().hex[:12]
        self._datasets[dataset_id] = transactions
        return dataset_id

    def get(self, dataset_id: str) -> list[Transaction] | None:
        return self._datasets.get(dataset_id)
