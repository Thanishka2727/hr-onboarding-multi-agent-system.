"""Audit log integration tests using a temporary SQLite database."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
from main import app  # noqa: E402
from seed_users import seed_users  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide a FastAPI TestClient seeded on an isolated temporary SQLite DB."""
    temp_db = tmp_path / "test_audit_hr_onboarding.db"
    monkeypatch.setattr(database, "DB_PATH", temp_db)

    with TestClient(app) as test_client:
        seed_users()
        yield test_client


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": "test123"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_task_status_change_creates_audit_entry(client: TestClient) -> None:
    """Verify PATCH /api/tasks/{id} writes a TASK_STATUS_CHANGED entry with old -> new."""
    hr_headers = _auth_headers(client, "hr@test.com")
    it_headers = _auth_headers(client, "it@test.com")

    gen_resp = client.post("/api/employees/EMP-2001/tasks/generate", headers=hr_headers)
    assert gen_resp.status_code == 201
    it_task = next(
        t for t in gen_resp.json()["tasks"] if t["assigned_department"] == "IT"
    )

    patch_resp = client.patch(
        f"/api/tasks/{it_task['task_id']}",
        headers=it_headers,
        json={"status": "Completed"},
    )
    assert patch_resp.status_code == 200

    audit_resp = client.get("/api/audit?limit=50", headers=hr_headers)
    assert audit_resp.status_code == 200
    entries = audit_resp.json()

    status_entries = [
        entry
        for entry in entries
        if entry["action"] == "TASK_STATUS_CHANGED"
        and entry["entity_id"] == str(it_task["task_id"])
    ]
    assert len(status_entries) == 1
    assert status_entries[0]["details"] == "Pending -> Completed"
    assert status_entries[0]["user_email"] == "it@test.com"


def test_audit_endpoint_access_control(client: TestClient) -> None:
    """Verify GET /api/audit returns 403 for IT and 200 for HR."""
    it_headers = _auth_headers(client, "it@test.com")
    hr_headers = _auth_headers(client, "hr@test.com")

    assert client.get("/api/audit", headers=it_headers).status_code == 403

    hr_resp = client.get("/api/audit?limit=50", headers=hr_headers)
    assert hr_resp.status_code == 200
    actions = {entry["action"] for entry in hr_resp.json()}
    assert "LOGIN" in actions
