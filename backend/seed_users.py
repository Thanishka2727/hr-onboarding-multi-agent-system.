"""Seed default test users (and EMP-2001 if missing) into SQLite."""

from auth import hash_password
from database import get_connection, init_db

DEFAULT_EMPLOYEE = {
    "employee_name": "Aarav Sharma",
    "employee_id": "EMP-2001",
    "department": "Engineering",
    "job_role": "Software Developer",
    "joining_date": "2026-12-01",
}

DEFAULT_USERS = [
    ("HR Admin", "hr@test.com", "test123", "HR", None),
    ("IT Specialist", "it@test.com", "test123", "IT", None),
    ("Engineering Manager", "manager@test.com", "test123", "Manager", None),
    ("Finance Officer", "finance@test.com", "test123", "Finance", None),
    ("Aarav Sharma", "employee@test.com", "test123", "Employee", "EMP-2001"),
]


def seed_users() -> None:
    """Ensure EMP-2001 and the 4 role test accounts exist in SQLite."""
    init_db()
    with get_connection() as conn:
        existing_emp = conn.execute(
            "SELECT employee_id FROM employees WHERE employee_id = ?",
            (DEFAULT_EMPLOYEE["employee_id"],),
        ).fetchone()
        if existing_emp is None:
            conn.execute(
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
                    DEFAULT_EMPLOYEE["employee_name"],
                    DEFAULT_EMPLOYEE["employee_id"],
                    DEFAULT_EMPLOYEE["department"],
                    DEFAULT_EMPLOYEE["job_role"],
                    DEFAULT_EMPLOYEE["joining_date"],
                ),
            )

        for name, email, password, role, employee_id in DEFAULT_USERS:
            existing_user = conn.execute(
                "SELECT user_id FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if existing_user is None:
                conn.execute(
                    """
                    INSERT INTO users (name, email, password_hash, role, employee_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, email, hash_password(password), role, employee_id),
                )

        conn.commit()


if __name__ == "__main__":
    seed_users()
    print("Seeded default users (hr@test.com, it@test.com, manager@test.com, employee@test.com).")
