"""SQLite database setup, connection helpers, and audit logging."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "hr_onboarding.db"


@contextmanager
def get_connection():
    """Yield a SQLite connection with foreign keys enabled and close it cleanly."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create application tables if they do not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_name TEXT NOT NULL,
                employee_id TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL,
                job_role TEXT NOT NULL,
                joining_date TEXT NOT NULL,
                employee_type TEXT NOT NULL DEFAULT 'Fresher'
                    CHECK (employee_type IN ('Fresher', 'Experienced')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        existing_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(employees)").fetchall()
        }
        if "employee_type" not in existing_cols:
            conn.execute(
                """
                ALTER TABLE employees
                ADD COLUMN employee_type TEXT NOT NULL DEFAULT 'Fresher'
                """
            )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS onboarding_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL,
                task_title TEXT NOT NULL,
                description TEXT NOT NULL,
                assigned_department TEXT NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('HR', 'IT', 'Manager', 'Finance', 'Employee')),
                employee_id TEXT NULL,
                FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE SET NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_email TEXT,
                action TEXT NOT NULL,
                entity TEXT NOT NULL,
                entity_id TEXT,
                details TEXT,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL,
                risk TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL,
                document_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Uploaded'
                    CHECK (status IN ('Uploaded', 'Approved', 'Rejected')),
                review_comment TEXT,
                uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_by TEXT,
                reviewed_at TEXT,
                FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
                UNIQUE (employee_id, document_type)
            )
            """
        )
        conn.commit()


def write_audit(
    conn: sqlite3.Connection,
    user: dict[str, Any] | sqlite3.Row | None,
    action: str,
    entity: str,
    entity_id: str | int | None,
    details: str | None = None,
) -> None:
    """Insert an audit log record using the active database connection."""
    user_id = user["user_id"] if user is not None else None
    user_email = user["email"] if user is not None else None
    conn.execute(
        """
        INSERT INTO audit_log (user_id, user_email, action, entity, entity_id, details)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            user_email,
            action,
            entity,
            str(entity_id) if entity_id is not None else None,
            details,
        ),
    )
