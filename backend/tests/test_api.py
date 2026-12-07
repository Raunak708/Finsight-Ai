import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Use isolated temporary SQLite DB for unit/integration tests
TEST_DB_PATH = BACKEND_DIR / "tests" / "test_finsight.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["OPENAI_API_KEY"] = ""

from database import Base, engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "FinSight AI"


def test_csv_upload_validation_errors(client: TestClient):
    # Non-CSV file
    res = client.post(
        "/api/transactions/upload",
        files={"file": ("data.txt", b"date,description,amount\n2026-10-01,Test,-10", "text/plain")},
    )
    assert res.status_code == 400
    assert ".csv" in res.json()["detail"].lower()

    # Missing required column
    res = client.post(
        "/api/transactions/upload",
        files={"file": ("bad.csv", b"date,description\n2026-10-01,Coffee", "text/csv")},
    )
    assert res.status_code == 400
    assert "amount" in res.json()["detail"].lower()

    # Invalid date
    res = client.post(
        "/api/transactions/upload",
        files={"file": ("bad_date.csv", b"date,description,amount\nnot-a-date,Coffee,-5.50", "text/csv")},
    )
    assert res.status_code == 400
    assert "date" in res.json()["detail"].lower()

    # Invalid numeric amount
    res = client.post(
        "/api/transactions/upload",
        files={"file": ("bad_amt.csv", b"date,description,amount\n2026-10-01,Coffee,abc", "text/csv")},
    )
    assert res.status_code == 400
    assert "amount" in res.json()["detail"].lower()


def test_load_sample_and_full_workflow(client: TestClient):
    # 1. Load 60-row sample dataset
    res = client.post("/api/transactions/load-sample")
    assert res.status_code == 201
    upload_data = res.json()
    assert upload_data["inserted_count"] == 60
    assert upload_data["anomalies_detected"] == 4

    # 2. Verify analytics summary
    summary_res = client.get("/api/analytics/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_transactions"] == 60
    assert summary["total_income"] > 18000
    assert summary["total_expenses"] > 7000
    assert summary["active_anomalies_count"] == 4
    assert len(summary["monthly_comparison"]) == 3
    assert [m["month"] for m in summary["monthly_comparison"]] == ["2026-09", "2026-10", "2026-11"]
    assert len(summary["category_breakdown"]) >= 6

    # 3. Verify transaction filtering (active anomalies)
    anomalies_res = client.get("/api/transactions", params={"anomaly_status": "active"})
    assert anomalies_res.status_code == 200
    anomalies_data = anomalies_res.json()
    assert anomalies_data["total"] == 4
    anomaly_descriptions = {item["description"] for item in anomalies_data["items"]}
    assert "Apple Store MacBook Pro Purchase" in anomaly_descriptions
    assert "Nobu Fine Dining Group Celebration" in anomaly_descriptions
    assert "Emergency Out-of-Network Clinic Visit" in anomaly_descriptions
    assert "Last-Minute International Flight Booking" in anomaly_descriptions

    # 4. Human-in-the-loop PATCH: verify an anomaly & edit category
    target_id = anomalies_data["items"][0]["id"]
    patch_res = client.patch(
        f"/api/transactions/{target_id}",
        json={"anomaly_verified": True, "category": "Entertainment"},
    )
    assert patch_res.status_code == 200
    patched = patch_res.json()
    assert patched["anomaly_verified"] is True
    assert patched["category"] == "Entertainment"

    # Active anomalies count should drop to 3
    summary_after = client.get("/api/analytics/summary").json()
    assert summary_after["active_anomalies_count"] == 3

    # 5. Chat endpoint & history persistence
    chat_res = client.post("/api/chat", json={"message": "Where did I overspend?"})
    assert chat_res.status_code == 200
    chat_body = chat_res.json()
    assert "Food" in chat_body["assistant_message"]["content"] or "Shopping" in chat_body["assistant_message"]["content"]
    assert "informational guidance" in chat_body["disclaimer"].lower()

    history_res = client.get("/api/chat/history")
    assert history_res.status_code == 200
    assert len(history_res.json()) == 2

    # 6. Export CSV & JSON reports
    csv_export = client.get("/api/reports/export", params={"format": "csv"})
    assert csv_export.status_code == 200
    assert "FinSight AI" in csv_export.text
    assert "Transaction Ledger" in csv_export.text

    json_export = client.get("/api/reports/export", params={"format": "json"})
    assert json_export.status_code == 200
    assert json_export.json()["summary"]["total_transactions"] == 60
