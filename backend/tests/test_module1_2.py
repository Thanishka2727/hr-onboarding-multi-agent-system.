"""End-to-end API tests for Module 1 and Module 2 using a temporary SQLite database."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/ is importable when running pytest from backend/ or repo root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
from auth import hash_password  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def hr_client(tmp_path, monkeypatch):
    """Provide an authenticated HR TestClient backed by a temporary SQLite file."""
    temp_db = tmp_path / "test_hr_onboarding.db"
    monkeypatch.setattr(database, "DB_PATH", temp_db)

    with TestClient(app) as test_client:
        with database.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role, employee_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                ("HR Admin", "hr@test.com", hash_password("test123"), "HR", None),
            )
            conn.commit()

        login_resp = test_client.post(
            "/api/auth/login",
            json={"email": "hr@test.com", "password": "test123"},
        )
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
        test_client.headers.update({"Authorization": f"Bearer {token}"})
        yield test_client


def test_employee_and_onboarding_task_lifecycle(hr_client: TestClient) -> None:
    """Verify employee creation, task generation, duplicate guard, retrieval, and completion."""
    # 1. POST /api/employees
    create_resp = hr_client.post(
        "/api/employees",
        json={
            "employee_name": "Aarav Sharma",
            "employee_id": "EMP-2001",
            "department": "Engineering",
            "job_role": "Software Developer",
            "joining_date": "2026-12-01",
        },
    )
    assert create_resp.status_code == 201
    created_employee = create_resp.json()
    assert created_employee["employee_id"] == "EMP-2001"
    assert created_employee["department"] == "Engineering"
    assert created_employee["job_role"] == "Software Developer"

    # 2. POST /api/employees/{id}/tasks/generate
    gen_resp = hr_client.post("/api/employees/EMP-2001/tasks/generate")
    assert gen_resp.status_code == 201
    gen_data = gen_resp.json()
    assert gen_data["employee_id"] == "EMP-2001"
    assert len(gen_data["tasks"]) > 0

    assigned_departments = {t["assigned_department"] for t in gen_data["tasks"]}
    assert {"IT", "HR", "Engineering"}.issubset(assigned_departments)
    assert all(t["status"] == "Pending" for t in gen_data["tasks"])

    # 3. POST /api/employees/{id}/tasks/generate again (expect 409)
    dup_resp = hr_client.post("/api/employees/EMP-2001/tasks/generate")
    assert dup_resp.status_code == 409
    assert "already been generated" in dup_resp.json()["detail"]

    # 4. GET /api/employees/{id}/tasks
    list_resp = hr_client.get("/api/employees/EMP-2001/tasks")
    assert list_resp.status_code == 200
    tasks = list_resp.json()
    assert len(tasks) == len(gen_data["tasks"])

    # 5. PATCH /api/tasks/{task_id} to Completed (HR updates an HR-assigned task)
    hr_task = next(t for t in tasks if t["assigned_department"] == "HR")
    target_task_id = hr_task["task_id"]
    patch_resp = hr_client.patch(
        f"/api/tasks/{target_task_id}",
        json={"status": "Completed"},
    )
    assert patch_resp.status_code == 200
    updated_task = patch_resp.json()
    assert updated_task["task_id"] == target_task_id
    assert updated_task["status"] == "Completed"

    # Confirm persisted status in GET /api/employees/{id}/tasks
    verify_resp = hr_client.get("/api/employees/EMP-2001/tasks")
    assert verify_resp.status_code == 200
    updated_map = {t["task_id"]: t["status"] for t in verify_resp.json()}
    assert updated_map[target_task_id] == "Completed"
