"""Risk monitoring, alert deduplication, and progress tests using a temp SQLite DB."""

from datetime import date, timedelta
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
from main import app  # noqa: E402
from monitoring import calculate_risk  # noqa: E402
from seed_users import seed_users  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide a FastAPI TestClient seeded on an isolated temporary SQLite DB."""
    temp_db = tmp_path / "test_monitoring_hr_onboarding.db"
    monkeypatch.setattr(database, "DB_PATH", temp_db)

    with TestClient(app) as test_client:
        seed_users()
        yield test_client


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": "test123"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_calculate_risk_boundaries() -> None:
    """Verify calculate_risk boundary conditions."""
    assert calculate_risk(days_left=3, pending_count=2) == "High"
    assert calculate_risk(days_left=4, pending_count=2) == "Medium"
    assert calculate_risk(days_left=7, pending_count=2) == "Medium"
    assert calculate_risk(days_left=8, pending_count=2) == "Low"
    assert calculate_risk(days_left=1, pending_count=0) == "None"
    assert calculate_risk(days_left=-2, pending_count=1) == "High"


def test_monitoring_risks_and_deduplicated_alerts(client: TestClient) -> None:
    """Verify High risk for employee joining in 2 days and single alert per day."""
    hr_headers = _auth_headers(client, "hr@test.com")
    joining_in_two_days = (date.today() + timedelta(days=2)).isoformat()

    create_resp = client.post(
        "/api/employees",
        headers=hr_headers,
        json={
            "employee_name": "Rohan Verma",
            "employee_id": "EMP-3010",
            "department": "Engineering",
            "job_role": "Software Developer",
            "joining_date": joining_in_two_days,
        },
    )
    assert create_resp.status_code == 201

    gen_resp = client.post(
        "/api/employees/EMP-3010/tasks/generate",
        headers=hr_headers,
    )
    assert gen_resp.status_code == 201

    risks_resp = client.get("/api/monitoring/risks", headers=hr_headers)
    assert risks_resp.status_code == 200
    risks = risks_resp.json()
    target = next(r for r in risks if r["employee_id"] == "EMP-3010")
    assert target["risk"] == "High"
    assert target["days_left"] == 2
    assert target["pending_count"] == 7

    # Run monitoring check twice on the same day -> only 1 alert stored.
    first_run = client.post("/api/monitoring/run", headers=hr_headers)
    assert first_run.status_code == 200
    assert first_run.json()["new_alerts_created"] == 1

    second_run = client.post("/api/monitoring/run", headers=hr_headers)
    assert second_run.status_code == 200
    assert second_run.json()["new_alerts_created"] == 0

    alerts_resp = client.get("/api/alerts", headers=hr_headers)
    assert alerts_resp.status_code == 200
    emp_alerts = [a for a in alerts_resp.json() if a["employee_id"] == "EMP-3010"]
    assert len(emp_alerts) == 1


def test_employee_progress_percentage(client: TestClient) -> None:
    """Verify progress endpoint returns exact percent after completing 2 of 7 tasks."""
    hr_headers = _auth_headers(client, "hr@test.com")
    emp_headers = _auth_headers(client, "employee@test.com")

    gen_resp = client.post(
        "/api/employees/EMP-2001/tasks/generate",
        headers=hr_headers,
    )
    assert gen_resp.status_code == 201
    tasks = gen_resp.json()["tasks"]
    assert len(tasks) == 7

    hr_tasks = [t for t in tasks if t["assigned_department"] == "HR"][:2]
    assert len(hr_tasks) == 2

    for task in hr_tasks:
        patch_resp = client.patch(
            f"/api/tasks/{task['task_id']}",
            headers=hr_headers,
            json={"status": "Completed"},
        )
        assert patch_resp.status_code == 200

    progress_resp = client.get("/api/employees/EMP-2001/progress", headers=emp_headers)
    assert progress_resp.status_code == 200
    progress = progress_resp.json()
    assert progress["total"] == 7
    assert progress["completed"] == 2
    assert progress["pending"] == 5
    assert progress["percent"] == round((2 / 7) * 100, 1)
