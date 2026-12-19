from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CSV = (
    "Date,Description,Amount\n"
    "2026-01-02,إيجار مكتب,-6500\n"
    "2026-01-10,Invoice payment - Client,20000\n"
    "2026-02-02,إيجار مكتب,-6500\n"
    "2026-02-10,Invoice payment - Client,21000\n"
)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_then_summary_forecast_anomalies():
    response = client.post("/api/upload", files={"file": ("statement.csv", CSV, "text/csv")})
    assert response.status_code == 200
    dataset_id = response.json()["dataset_id"]
    assert response.json()["transaction_count"] == 4

    summary = client.get(f"/api/datasets/{dataset_id}/summary").json()
    assert summary["total_income"] == 41000
    assert summary["total_expenses"] == 13000

    forecast = client.get(f"/api/datasets/{dataset_id}/forecast").json()
    assert set(forecast["totals"]) == {"30", "60", "90"}

    anomalies = client.get(f"/api/datasets/{dataset_id}/anomalies")
    assert anomalies.status_code == 200


def test_demo_endpoint():
    response = client.post("/api/demo")
    assert response.status_code == 200
    assert response.json()["transaction_count"] > 50


def test_unknown_dataset_404():
    assert client.get("/api/datasets/nope/summary").status_code == 404


def test_bad_csv_422():
    response = client.post("/api/upload", files={"file": ("x.csv", "Foo,Bar\n1,2\n", "text/csv")})
    assert response.status_code == 422
