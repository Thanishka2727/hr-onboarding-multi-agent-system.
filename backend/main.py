"""FastAPI application for the HR Onboarding Multi-Agent System prototype."""

from contextlib import asynccontextmanager
from datetime import date
import sqlite3

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from auth import (
    create_access_token,
    get_current_user,
    require_roles,
    verify_password,
)
from database import get_connection, init_db, write_audit
from models import (
    AlertResponse,
    AuditLogResponse,
    DepartmentTaskResponse,
    EmployeeCreate,
    EmployeeProgressResponse,
    EmployeeResponse,
    LoginRequest,
    LoginResponse,
    MonitoringRunResponse,
    OnboardingTaskResponse,
    RiskReportItem,
    TaskGenerationResponse,
    TaskStatusUpdate,
    UserResponse,
)
from monitoring import (
    get_risk_report,
    run_daily_monitoring_job,
    store_high_risk_alerts,
)
from task_generator import default_task_generator

MANAGER_ALLOWED_TASK_DEPARTMENTS = ("Engineering", "Product", "Design")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite and run the daily risk monitoring scheduler."""
    init_db()
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_daily_monitoring_job,
        trigger="interval",
        days=1,
        id="daily_risk_check",
        replace_existing=True,
    )
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="HR Onboarding Multi-Agent System API",
    description=(
        "Prototype backend for Employee Profile Creation, Onboarding Task Generation, "
        "Audit Logging, and Risk Monitoring."
    ),
    version="0.4.0",
    lifespan=lifespan,
)

# Allow the Vite development server to call the FastAPI backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _fetch_employee_or_404(conn: sqlite3.Connection, employee_id: str) -> sqlite3.Row:
    """Return an employee row by Employee ID or raise HTTP 404."""
    normalized_id = employee_id.strip().upper()
    row = conn.execute(
        """
        SELECT id, employee_name, employee_id, department, job_role, joining_date, created_at
        FROM employees
        WHERE employee_id = ?
        """,
        (normalized_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee '{normalized_id}' was not found.",
        )
    return row


def _fetch_tasks_for_employee(
    conn: sqlite3.Connection, employee_id: str
) -> list[OnboardingTaskResponse]:
    """Return all onboarding tasks stored for an employee."""
    rows = conn.execute(
        """
        SELECT
            id AS task_id,
            employee_id,
            task_title,
            description,
            assigned_department,
            due_date,
            status,
            created_at
        FROM onboarding_tasks
        WHERE employee_id = ?
        ORDER BY due_date ASC, id ASC
        """,
        (employee_id,),
    ).fetchall()
    return [OnboardingTaskResponse(**dict(row)) for row in rows]


def _authorize_employee_scope(current_user: dict, employee_id: str) -> None:
    """Allow HR/Manager, or an Employee accessing their own employee_id."""
    role = current_user["role"]
    if role == "Employee":
        if (current_user.get("employee_id") or "").upper() != employee_id.strip().upper():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not allowed",
            )
    elif role not in ("HR", "Manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed",
        )


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """Simple endpoint to verify the backend is running."""
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """Authenticate a user with email and password and return a JWT token."""
    with get_connection() as conn:
        user = conn.execute(
            """
            SELECT user_id, name, email, password_hash, role, employee_id
            FROM users
            WHERE email = ?
            """,
            (payload.email,),
        ).fetchone()

        if user is None or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        write_audit(
            conn,
            user,
            "LOGIN",
            "user",
            user["user_id"],
            f"Logged in ({user['role']})",
        )
        conn.commit()

    access_token = create_access_token(
        data={
            "sub": user["email"],
            "role": user["role"],
            "name": user["name"],
            "user_id": user["user_id"],
        }
    )

    return LoginResponse(
        access_token=access_token,
        role=user["role"],
        name=user["name"],
        email=user["email"],
        employee_id=user["employee_id"],
    )


@app.get("/api/auth/me", response_model=UserResponse)
def read_current_user(current_user: dict = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return UserResponse(**current_user)


@app.get("/api/employees", response_model=list[EmployeeResponse])
def get_employees(
    _: dict = Depends(require_roles("HR", "Manager")),
) -> list[EmployeeResponse]:
    """Retrieve all registered employees, newest first (HR and Manager only)."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, employee_name, employee_id, department, job_role, joining_date, created_at
            FROM employees
            ORDER BY id DESC
            """
        ).fetchall()

    return [EmployeeResponse(**dict(row)) for row in rows]


@app.post(
    "/api/employees",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_employee(
    payload: EmployeeCreate,
    current_user: dict = Depends(require_roles("HR")),
) -> EmployeeResponse:
    """Validate and save a new employee profile into SQLite (HR only)."""
    with get_connection() as conn:
        try:
            cursor = conn.execute(
                """
                INSERT INTO employees (
                    employee_name,
                    employee_id,
                    department,
                    job_role,
                    joining_date
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.employee_name,
                    payload.employee_id,
                    payload.department,
                    payload.job_role,
                    payload.joining_date.isoformat(),
                ),
            )
            write_audit(
                conn,
                current_user,
                "EMPLOYEE_CREATED",
                "employee",
                payload.employee_id,
                f"{payload.employee_name} ({payload.department} - {payload.job_role})",
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Employee ID '{payload.employee_id}' is already registered.",
            )

        created_row = conn.execute(
            """
            SELECT id, employee_name, employee_id, department, job_role, joining_date, created_at
            FROM employees
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

    return EmployeeResponse(**dict(created_row))


@app.post(
    "/api/employees/{employee_id}/tasks/generate",
    response_model=TaskGenerationResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_employee_tasks(
    employee_id: str,
    current_user: dict = Depends(require_roles("HR")),
) -> TaskGenerationResponse:
    """Generate and persist role-based onboarding tasks for an employee (HR only)."""
    with get_connection() as conn:
        employee = _fetch_employee_or_404(conn, employee_id)
        canonical_employee_id = employee["employee_id"]

        existing_count = conn.execute(
            "SELECT COUNT(*) FROM onboarding_tasks WHERE employee_id = ?",
            (canonical_employee_id,),
        ).fetchone()[0]
        if existing_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Onboarding tasks have already been generated for employee "
                    f"'{canonical_employee_id}'."
                ),
            )

        generated_tasks = default_task_generator.generate_tasks(
            employee_name=employee["employee_name"],
            department=employee["department"],
            job_role=employee["job_role"],
            joining_date=date.fromisoformat(employee["joining_date"]),
        )

        conn.executemany(
            """
            INSERT INTO onboarding_tasks (
                employee_id,
                task_title,
                description,
                assigned_department,
                due_date,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    canonical_employee_id,
                    task.task_title,
                    task.description,
                    task.assigned_department,
                    task.due_date,
                    task.status,
                )
                for task in generated_tasks
            ],
        )
        write_audit(
            conn,
            current_user,
            "TASKS_GENERATED",
            "employee",
            canonical_employee_id,
            f"Generated {len(generated_tasks)} onboarding tasks",
        )
        conn.commit()

        saved_tasks = _fetch_tasks_for_employee(conn, canonical_employee_id)

    return TaskGenerationResponse(
        employee_id=canonical_employee_id,
        message=f"Generated {len(saved_tasks)} onboarding tasks for {employee['employee_name']}.",
        tasks=saved_tasks,
    )


@app.get(
    "/api/employees/{employee_id}/tasks",
    response_model=list[OnboardingTaskResponse],
)
def get_employee_tasks(
    employee_id: str,
    current_user: dict = Depends(get_current_user),
) -> list[OnboardingTaskResponse]:
    """Retrieve onboarding tasks for an employee (HR/Manager or matching Employee)."""
    _authorize_employee_scope(current_user, employee_id)

    with get_connection() as conn:
        employee = _fetch_employee_or_404(conn, employee_id)
        return _fetch_tasks_for_employee(conn, employee["employee_id"])


@app.get(
    "/api/employees/{employee_id}/progress",
    response_model=EmployeeProgressResponse,
)
def get_employee_progress(
    employee_id: str,
    current_user: dict = Depends(get_current_user),
) -> EmployeeProgressResponse:
    """Return task completion counts and percentage for an employee."""
    _authorize_employee_scope(current_user, employee_id)

    with get_connection() as conn:
        employee = _fetch_employee_or_404(conn, employee_id)
        canonical_id = employee["employee_id"]
        counts = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM onboarding_tasks
            WHERE employee_id = ?
            """,
            (canonical_id,),
        ).fetchone()

    total = counts["total"] or 0
    completed = counts["completed"] or 0
    pending = total - completed
    percent = round((completed / total) * 100, 1) if total > 0 else 0.0

    return EmployeeProgressResponse(
        employee_id=canonical_id,
        total=total,
        completed=completed,
        pending=pending,
        percent=percent,
    )


@app.get("/api/tasks", response_model=list[DepartmentTaskResponse])
def get_tasks_by_department(
    department: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
) -> list[DepartmentTaskResponse]:
    """Retrieve tasks filtered by assigned department for HR, IT, or Manager."""
    role = current_user["role"]

    if role == "HR":
        filter_departments = [department] if department else None
    elif role == "IT":
        if department != "IT":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not allowed",
            )
        filter_departments = ["IT"]
    elif role == "Manager":
        if department is not None:
            if department not in MANAGER_ALLOWED_TASK_DEPARTMENTS:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not allowed",
                )
            filter_departments = [department]
        else:
            filter_departments = list(MANAGER_ALLOWED_TASK_DEPARTMENTS)
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed",
        )

    base_query = """
        SELECT
            t.id AS task_id,
            t.employee_id,
            e.employee_name,
            t.task_title,
            t.description,
            t.assigned_department,
            t.due_date,
            t.status,
            t.created_at
        FROM onboarding_tasks t
        JOIN employees e ON e.employee_id = t.employee_id
    """
    params: list[str] = []
    if filter_departments is not None:
        placeholders = ", ".join("?" for _ in filter_departments)
        base_query += f" WHERE t.assigned_department IN ({placeholders})"
        params.extend(filter_departments)

    base_query += " ORDER BY t.due_date ASC, t.id ASC"

    with get_connection() as conn:
        rows = conn.execute(base_query, params).fetchall()

    return [DepartmentTaskResponse(**dict(row)) for row in rows]


@app.patch("/api/tasks/{task_id}", response_model=OnboardingTaskResponse)
def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    current_user: dict = Depends(get_current_user),
) -> OnboardingTaskResponse:
    """Update task status with department-scoped RBAC rules and audit logging."""
    role = current_user["role"]
    if role == "Employee" or role not in ("HR", "IT", "Manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed",
        )

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id, assigned_department, status FROM onboarding_tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Onboarding task '{task_id}' was not found.",
            )

        assigned_dept = existing["assigned_department"]
        if role == "IT" and assigned_dept != "IT":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not allowed",
            )
        if role == "Manager" and assigned_dept not in MANAGER_ALLOWED_TASK_DEPARTMENTS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not allowed",
            )

        old_status = existing["status"]
        conn.execute(
            "UPDATE onboarding_tasks SET status = ? WHERE id = ?",
            (payload.status, task_id),
        )
        write_audit(
            conn,
            current_user,
            "TASK_STATUS_CHANGED",
            "task",
            task_id,
            f"{old_status} -> {payload.status}",
        )
        conn.commit()

        updated_row = conn.execute(
            """
            SELECT
                id AS task_id,
                employee_id,
                task_title,
                description,
                assigned_department,
                due_date,
                status,
                created_at
            FROM onboarding_tasks
            WHERE id = ?
            """,
            (task_id,),
        ).fetchone()

    return OnboardingTaskResponse(**dict(updated_row))


@app.get("/api/audit", response_model=list[AuditLogResponse])
def get_audit_log(
    limit: int = Query(default=50, ge=1, le=200),
    _: dict = Depends(require_roles("HR")),
) -> list[AuditLogResponse]:
    """Return newest audit log entries (HR only)."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, user_email, action, entity, entity_id, details, timestamp
            FROM audit_log
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [AuditLogResponse(**dict(row)) for row in rows]


@app.get("/api/monitoring/risks", response_model=list[RiskReportItem])
def get_monitoring_risks(
    _: dict = Depends(require_roles("HR")),
) -> list[RiskReportItem]:
    """Return risk report for employees with pending tasks, sorted High first (HR only)."""
    with get_connection() as conn:
        report = get_risk_report(conn)
    return [RiskReportItem(**item) for item in report]


@app.post("/api/monitoring/run", response_model=MonitoringRunResponse)
def trigger_monitoring_run(
    _: dict = Depends(require_roles("HR")),
) -> MonitoringRunResponse:
    """Manually trigger the High-risk alert check (HR only)."""
    with get_connection() as conn:
        created_alerts = store_high_risk_alerts(conn)
        risks = get_risk_report(conn)

    return MonitoringRunResponse(
        new_alerts_created=len(created_alerts),
        alerts=[AlertResponse(**a) for a in created_alerts],
        risks=[RiskReportItem(**r) for r in risks],
    )


@app.get("/api/alerts", response_model=list[AlertResponse])
def get_alerts(
    _: dict = Depends(require_roles("HR")),
) -> list[AlertResponse]:
    """Return stored High-risk onboarding alerts, newest first (HR only)."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, employee_id, risk, message, created_at
            FROM alerts
            ORDER BY id DESC
            """
        ).fetchall()

    return [AlertResponse(**dict(row)) for row in rows]
