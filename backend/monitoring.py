"""Plain Python onboarding risk monitoring and daily alert persistence."""

from datetime import date, datetime, timezone
import sqlite3

from database import get_connection

RISK_SORT_ORDER = {"High": 0, "Medium": 1, "Low": 2, "None": 3}


def calculate_risk(days_left: int, pending_count: int) -> str:
    """Compute onboarding delay risk from days until joining and pending task count."""
    if pending_count <= 0:
        return "None"
    if days_left <= 3:
        return "High"
    if days_left <= 7:
        return "Medium"
    return "Low"


def get_risk_report(
    conn: sqlite3.Connection, today: date | None = None
) -> list[dict]:
    """Return risk details for every employee with at least one pending task, High first."""
    target_today = today or date.today()

    employee_rows = conn.execute(
        """
        SELECT employee_id, employee_name, department, joining_date
        FROM employees
        """
    ).fetchall()

    pending_rows = conn.execute(
        """
        SELECT employee_id, task_title, assigned_department
        FROM onboarding_tasks
        WHERE status = 'Pending'
        ORDER BY due_date ASC, id ASC
        """
    ).fetchall()

    tasks_by_employee: dict[str, list[dict[str, str]]] = {}
    for row in pending_rows:
        tasks_by_employee.setdefault(row["employee_id"], []).append(
            {
                "task_title": row["task_title"],
                "assigned_department": row["assigned_department"],
            }
        )

    report: list[dict] = []
    for emp in employee_rows:
        pending_tasks = tasks_by_employee.get(emp["employee_id"], [])
        pending_count = len(pending_tasks)
        if pending_count == 0:
            continue

        joining_dt = date.fromisoformat(emp["joining_date"])
        days_left = (joining_dt - target_today).days
        risk = calculate_risk(days_left, pending_count)

        report.append(
            {
                "employee_id": emp["employee_id"],
                "employee_name": emp["employee_name"],
                "department": emp["department"],
                "joining_date": emp["joining_date"],
                "pending_count": pending_count,
                "days_left": days_left,
                "risk": risk,
                "pending_tasks": pending_tasks,
            }
        )

    report.sort(
        key=lambda item: (
            RISK_SORT_ORDER.get(item["risk"], 99),
            item["days_left"],
            item["employee_id"],
        )
    )
    return report


def store_high_risk_alerts(
    conn: sqlite3.Connection, today: date | None = None
) -> list[dict]:
    """Store one alert per High-risk employee without duplicating same-day alerts."""
    target_today = today or date.today()
    today_str = target_today.isoformat()
    report = get_risk_report(conn, today=target_today)

    created_alerts: list[dict] = []
    for item in report:
        if item["risk"] != "High":
            continue

        existing = conn.execute(
            """
            SELECT id
            FROM alerts
            WHERE employee_id = ? AND risk = ? AND substr(created_at, 1, 10) = ?
            """,
            (item["employee_id"], "High", today_str),
        ).fetchone()
        if existing is not None:
            continue

        message = (
            f"{item['employee_name']} ({item['employee_id']}) has "
            f"{item['pending_count']} pending task(s) with {item['days_left']} day(s) "
            f"remaining before joining ({item['joining_date']})."
        )
        timestamp_str = f"{today_str} {datetime.now(timezone.utc).strftime('%H:%M:%S')}"
        cursor = conn.execute(
            """
            INSERT INTO alerts (employee_id, risk, message, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (item["employee_id"], "High", message, timestamp_str),
        )
        row = conn.execute(
            "SELECT id, employee_id, risk, message, created_at FROM alerts WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        created_alerts.append(dict(row))

    conn.commit()
    return created_alerts


def run_daily_monitoring_job() -> None:
    """Scheduled background job that evaluates risks and creates High-risk alerts."""
    with get_connection() as conn:
        store_high_risk_alerts(conn)
