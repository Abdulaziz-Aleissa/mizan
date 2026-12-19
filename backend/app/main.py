"""Mizan API — SME cashflow copilot.

Upload a bank-statement CSV (or load the synthetic demo), then query
summary, forecast, and anomalies for that dataset. No banking credentials
are ever requested; statement data lives only in process memory.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .analytics import summarize
from .anomalies import detect_anomalies
from .categorizer import Categorizer
from .forecast import forecast as build_forecast
from .models import Anomaly, Forecast, Summary, Transaction, UploadResponse
from .parser import ParseResult, parse_statement_csv
from .store import DatasetStore

app = FastAPI(title="Mizan API", version="0.1.0", description="SME cashflow copilot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = DatasetStore()
categorizer = Categorizer()


def _ingest(result: ParseResult) -> UploadResponse:
    transactions = []
    for idx, row in enumerate(result.rows, start=1):
        category, confidence, source = categorizer.categorize(row.description, row.amount)
        transactions.append(Transaction(
            id=idx,
            date=row.date,
            description=row.description,
            amount=row.amount,
            category=category,
            confidence=confidence,
            categorization_source=source,
        ))
    dataset_id = store.add(transactions)
    return UploadResponse(
        dataset_id=dataset_id,
        transaction_count=len(transactions),
        date_from=transactions[0].date if transactions else None,
        date_to=transactions[-1].date if transactions else None,
        skipped_rows=result.skipped,
    )


def _dataset(dataset_id: str) -> list[Transaction]:
    transactions = store.get(dataset_id)
    if transactions is None:
        raise HTTPException(status_code=404, detail="Dataset not found (datasets are kept in memory only)")
    return transactions


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "mizan-api", "version": app.version}


@app.post("/api/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    content = await file.read()
    try:
        result = parse_statement_csv(content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not result.rows:
        raise HTTPException(status_code=422, detail="No valid transactions found in the CSV")
    return _ingest(result)


@app.post("/api/demo", response_model=UploadResponse)
def load_demo() -> UploadResponse:
    env = os.environ.get("MIZAN_DEMO_CSV")
    candidates = [
        Path(env) if env else None,
        Path(__file__).resolve().parents[2] / "data" / "demo_statement.csv",
        Path("/app/data/demo_statement.csv"),
    ]
    for candidate in candidates:
        if candidate and candidate.exists():
            return _ingest(parse_statement_csv(candidate.read_bytes()))
    raise HTTPException(status_code=500, detail="Demo data file not found")


@app.get("/api/datasets/{dataset_id}/transactions", response_model=list[Transaction])
def transactions(dataset_id: str) -> list[Transaction]:
    return _dataset(dataset_id)


@app.get("/api/datasets/{dataset_id}/summary", response_model=Summary)
def summary(dataset_id: str) -> Summary:
    return summarize(dataset_id, _dataset(dataset_id))


@app.get("/api/datasets/{dataset_id}/forecast", response_model=Forecast)
def forecast(dataset_id: str) -> Forecast:
    return build_forecast(dataset_id, _dataset(dataset_id))


@app.get("/api/datasets/{dataset_id}/anomalies", response_model=list[Anomaly])
def anomalies(dataset_id: str) -> list[Anomaly]:
    return detect_anomalies(_dataset(dataset_id))
