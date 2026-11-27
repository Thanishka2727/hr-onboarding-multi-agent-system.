"""Pydantic models for validating employee profiles and onboarding tasks."""

from datetime import date
import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator


EMPLOYEE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
TaskStatus = Literal["Pending", "Completed"]


class EmployeeCreate(BaseModel):
    """Schema for creating a new employee profile."""

    employee_name: str = Field(..., min_length=2, max_length=100)
    employee_id: str = Field(..., min_length=2, max_length=30)
    department: str = Field(..., min_length=2, max_length=60)
    job_role: str = Field(..., min_length=2, max_length=80)
    joining_date: date

    @field_validator("employee_name", "employee_id", "department", "job_role", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        """Trim surrounding whitespace so blank-only strings fail validation."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("employee_id")
    @classmethod
    def validate_employee_id(cls, value: str) -> str:
        """Restrict Employee ID to letters, numbers, hyphens, and underscores."""
        if not EMPLOYEE_ID_PATTERN.match(value):
            raise ValueError(
                "Employee ID can only contain letters, numbers, hyphens (-), and underscores (_)."
            )
        return value.upper()


class EmployeeResponse(BaseModel):
    """Schema returned when reading employee records from SQLite."""

    id: int
    employee_name: str
    employee_id: str
    department: str
    job_role: str
    joining_date: str
    created_at: str


class OnboardingTaskResponse(BaseModel):
    """Schema returned when reading onboarding tasks from SQLite."""

    task_id: int
    employee_id: str
    task_title: str
    description: str
    assigned_department: str
    due_date: str
    status: TaskStatus
    created_at: str


class TaskGenerationResponse(BaseModel):
    """Response returned after generating onboarding tasks for an employee."""

    employee_id: str
    message: str
    tasks: list[OnboardingTaskResponse]


class TaskStatusUpdate(BaseModel):
    """Payload for updating an onboarding task's completion status."""

    status: TaskStatus


UserRole = Literal["HR", "IT", "Manager", "Employee"]


class LoginRequest(BaseModel):
    """Credentials payload for logging into the HR Onboarding dashboard."""

    email: str = Field(..., min_length=3, max_length=120)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Trim and lowercase email addresses consistently."""
        if isinstance(value, str):
            return value.strip().lower()
        return value


class LoginResponse(BaseModel):
    """JWT access token and user identity returned on login."""

    access_token: str
    token_type: str = "bearer"
    role: UserRole
    name: str
    email: str
    employee_id: str | None = None


class UserResponse(BaseModel):
    """Authenticated user profile returned by /api/auth/me."""

    user_id: int
    name: str
    email: str
    role: UserRole
    employee_id: str | None = None
