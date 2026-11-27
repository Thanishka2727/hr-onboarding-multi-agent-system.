"""Authentication and role-based authorization tests using a temporary SQLite database."""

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
    """Provide a FastAPI TestClient seeded with default test users on a temp SQLite DB."""
    temp_db = tmp_path / "test_auth_hr_onboarding.db"
    monkeypatch.setattr(database, "DB_PATH", temp_db)

    with TestClient(app) as test_client:
        seed_users()
        yield test_client


def _auth_headers(client: TestClient, email: str, password: str = "test123") -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_login_success_and_wrong_password(client: TestClient) -> None:
    """Verify valid login returns token + role + name, and wrong password returns 401."""
    ok_resp = client.post(
        "/api/auth/login",
        json={"email": "hr@test.com", "password": "test123"},
    )
    assert ok_resp.status_code == 200
    data = ok_resp.json()
    assert data["access_token"]
    assert data["role"] == "HR"
    assert data["name"] == "HR Admin"

    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "hr@test.com"

    bad_resp = client.post(
        "/api/auth/login",
        json={"email": "hr@test.com", "password": "wrong-password"},
    )
    assert bad_resp.status_code == 401


def test_endpoints_require_token_401(client: TestClient) -> None:
    """Verify protected endpoints return 401 when no Bearer token is provided."""
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/employees").status_code == 401
    assert (
        client.post(
            "/api/employees",
            json={
                "employee_name": "Test User",
                "employee_id": "EMP-3001",
                "department": "Engineering",
                "job_role": "Software Developer",
                "joining_date": "2026-12-10",
            },
        ).status_code
        == 401
    )


def test_employee_gets_403_on_create_employee(client: TestClient) -> None:
    """Verify an Employee account is forbidden from creating new employees."""
    emp_headers = _auth_headers(client, "employee@test.com")
    resp = client.post(
        "/api/employees",
        headers=emp_headers,
        json={
            "employee_name": "Blocked User",
            "employee_id": "EMP-3002",
            "department": "Product",
            "job_role": "Product Manager",
            "joining_date": "2026-12-10",
        },
    )
    assert resp.status_code == 403


def test_it_can_complete_it_task_but_403_on_hr_task(client: TestClient) -> None:
    """Verify IT can update IT-assigned tasks to Completed, but gets 403 on HR tasks."""
    hr_headers = _auth_headers(client, "hr@test.com")
    it_headers = _auth_headers(client, "it@test.com")

    gen_resp = client.post(
        "/api/employees/EMP-2001/tasks/generate",
        headers=hr_headers,
    )
    assert gen_resp.status_code == 201
    tasks = gen_resp.json()["tasks"]

    it_task = next(t for t in tasks if t["assigned_department"] == "IT")
    hr_task = next(t for t in tasks if t["assigned_department"] == "HR")

    it_patch = client.patch(
        f"/api/tasks/{it_task['task_id']}",
        headers=it_headers,
        json={"status": "Completed"},
    )
    assert it_patch.status_code == 200
    assert it_patch.json()["status"] == "Completed"

    hr_patch = client.patch(
        f"/api/tasks/{hr_task['task_id']}",
        headers=it_headers,
        json={"status": "Completed"},
    )
    assert hr_patch.status_code == 403


def test_employee_reads_own_tasks_but_403_on_other_employee(client: TestClient) -> None:
    """Verify Employee can read EMP-2001 tasks but gets 403 for another employee."""
    hr_headers = _auth_headers(client, "hr@test.com")
    emp_headers = _auth_headers(client, "employee@test.com")

    # Create a second employee and generate tasks for both.
    create_other = client.post(
        "/api/employees",
        headers=hr_headers,
        json={
            "employee_name": "Priya Nair",
            "employee_id": "EMP-2002",
            "department": "Product",
            "job_role": "Product Manager",
            "joining_date": "2026-12-05",
        },
    )
    assert create_other.status_code == 201
    assert (
        client.post("/api/employees/EMP-2001/tasks/generate", headers=hr_headers).status_code
        == 201
    )
    assert (
        client.post("/api/employees/EMP-2002/tasks/generate", headers=hr_headers).status_code
        == 201
    )

    own_resp = client.get("/api/employees/EMP-2001/tasks", headers=emp_headers)
    assert own_resp.status_code == 200
    assert len(own_resp.json()) > 0

    other_resp = client.get("/api/employees/EMP-2002/tasks", headers=emp_headers)
    assert other_resp.status_code == 403


def test_hr_can_complete_hr_task_but_403_on_it_task(client: TestClient) -> None:
    """Verify HR can complete HR tasks but gets 403 with clear message on IT tasks."""
    hr_headers = _auth_headers(client, "hr@test.com")

    gen_resp = client.post(
        "/api/employees/EMP-2001/tasks/generate",
        headers=hr_headers,
    )
    assert gen_resp.status_code == 201
    tasks = gen_resp.json()["tasks"]

    it_task = next(t for t in tasks if t["assigned_department"] == "IT")
    hr_task = next(t for t in tasks if t["assigned_department"] == "HR")

    it_patch = client.patch(
        f"/api/tasks/{it_task['task_id']}",
        headers=hr_headers,
        json={"status": "Completed"},
    )
    assert it_patch.status_code == 403
    assert (
        it_patch.json()["detail"]
        == "HR can view this task but only the assigned department can update it."
    )

    hr_patch = client.patch(
        f"/api/tasks/{hr_task['task_id']}",
        headers=hr_headers,
        json={"status": "Completed"},
    )
    assert hr_patch.status_code == 200
    assert hr_patch.json()["status"] == "Completed"


def test_finance_can_complete_finance_task_but_403_on_it_task(
    client: TestClient,
) -> None:
    """Verify Finance can fetch and complete Finance tasks, but gets 403 on IT tasks."""
    hr_headers = _auth_headers(client, "hr@test.com")
    finance_headers = _auth_headers(client, "finance@test.com")

    gen_resp = client.post(
        "/api/employees/EMP-2001/tasks/generate",
        headers=hr_headers,
    )
    assert gen_resp.status_code == 201

    fin_list = client.get("/api/tasks?department=Finance", headers=finance_headers)
    assert fin_list.status_code == 200
    fin_tasks = fin_list.json()
    assert len(fin_tasks) > 0
    assert all(t["assigned_department"] == "Finance" for t in fin_tasks)

    fin_patch = client.patch(
        f"/api/tasks/{fin_tasks[0]['task_id']}",
        headers=finance_headers,
        json={"status": "Completed"},
    )
    assert fin_patch.status_code == 200
    assert fin_patch.json()["status"] == "Completed"

    all_tasks = client.get("/api/employees/EMP-2001/tasks", headers=hr_headers).json()
    it_task = next(t for t in all_tasks if t["assigned_department"] == "IT")
    it_patch = client.patch(
        f"/api/tasks/{it_task['task_id']}",
        headers=finance_headers,
        json={"status": "Completed"},
    )
    assert it_patch.status_code == 403

