"""Pydantic models for validating employee profiles and onboarding tasks."""

from datetime import date
import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator


EMPLOYEE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
TaskStatus = Literal["Pending", "Completed"]
EmployeeType = Literal["Fresher", "Experienced"]
DocumentStatus = Literal["Missing", "Uploaded", "Approved", "Rejected"]
DocumentReviewStatus = Literal["Approved", "Rejected"]


class EmployeeCreate(BaseModel):
    """Schema for creating a new employee profile."""

    employee_name: str = Field(..., min_length=2, max_length=100)
    employee_id: str = Field(..., min_length=2, max_length=30)
    department: str = Field(..., min_length=2, max_length=60)
    job_role: str = Field(..., min_length=2, max_length=80)
    joining_date: date
    employee_type: EmployeeType = "Fresher"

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
    employee_type: EmployeeType = "Fresher"
    approved_documents_count: int = 0
    required_documents_count: int = 4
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


UserRole = Literal["HR", "IT", "Manager", "Finance", "Employee"]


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


class AuditLogResponse(BaseModel):
    """Audit log entry returned by GET /api/audit."""

    id: int
    user_id: int | None = None
    user_email: str | None = None
    action: str
    entity: str
    entity_id: str | None = None
    details: str | None = None
    timestamp: str


class PendingTaskSummary(BaseModel):
    """Pending task title and responsible department in a risk report item."""

    task_title: str
    assigned_department: str


class RiskReportItem(BaseModel):
    """Risk summary for an employee with pending onboarding tasks."""

    employee_id: str
    employee_name: str
    department: str
    joining_date: str
    pending_count: int
    days_left: int
    risk: str
    pending_tasks: list[PendingTaskSummary]


class AlertResponse(BaseModel):
    """High-risk onboarding alert stored in SQLite."""

    id: int
    employee_id: str
    risk: str
    message: str
    created_at: str


class MonitoringRunResponse(BaseModel):
    """Response returned by POST /api/monitoring/run."""

    new_alerts_created: int
    alerts: list[AlertResponse]
    risks: list[RiskReportItem]


class EmployeeProgressResponse(BaseModel):
    """Onboarding completion progress for a single employee."""

    employee_id: str
    total: int
    completed: int
    pending: int
    percent: float


class DepartmentTaskResponse(OnboardingTaskResponse):
    """Task record enriched with employee_name for department task dashboards."""

    employee_name: str


class DocumentItemResponse(BaseModel):
    """Status and metadata for a required onboarding document."""

    id: int | None = None
    employee_id: str
    document_type: str
    original_filename: str | None = None
    status: DocumentStatus
    review_comment: str | None = None
    uploaded_at: str | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None


class DocumentReviewRequest(BaseModel):
    """Payload for HR document approval or rejection."""

    status: DocumentReviewStatus
    comment: str | None = None

    @model_validator(mode="after")
    def require_comment_on_reject(self):
        """Ensure HR provides a non-empty reason when rejecting a document."""
        if self.comment is not None:
            self.comment = self.comment.strip()
        if self.status == "Rejected" and not self.comment:
            raise ValueError("A review comment is required when rejecting a document.")
        return self
