"""Modular onboarding task generator.

Currently uses rule-based role and department templates from `task_templates.py`.
Designed so an LLM-based generator implementing `generate_tasks` can replace
`TemplateTaskGenerator` later without changing API routes or database logic.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

from task_templates import (
    COMMON_ONBOARDING_TASKS,
    DEPARTMENT_FALLBACK_TASKS,
    GENERIC_FALLBACK_TASKS,
    ROLE_KEYWORD_MAP,
    ROLE_TEMPLATES,
    TaskTemplate,
)


@dataclass(frozen=True)
class GeneratedTask:
    """Structured task output produced by any task generator implementation."""

    task_title: str
    description: str
    assigned_department: str
    due_date: str
    status: str = "Pending"


class TaskGenerator(Protocol):
    """Interface for onboarding task generators (template-based or LLM-based)."""

    def generate_tasks(
        self,
        employee_name: str,
        department: str,
        job_role: str,
        joining_date: date,
    ) -> list[GeneratedTask]:
        ...


class TemplateTaskGenerator:
    """Rule-based generator using predefined role and department templates."""

    @staticmethod
    def _resolve_role_templates(department: str, job_role: str) -> list[TaskTemplate]:
        normalized_role = job_role.strip().lower()

        for keywords, template_key in ROLE_KEYWORD_MAP:
            if any(keyword in normalized_role for keyword in keywords):
                return ROLE_TEMPLATES[template_key]

        if department in DEPARTMENT_FALLBACK_TASKS:
            return DEPARTMENT_FALLBACK_TASKS[department]

        return GENERIC_FALLBACK_TASKS

    def generate_tasks(
        self,
        employee_name: str,
        department: str,
        job_role: str,
        joining_date: date,
    ) -> list[GeneratedTask]:
        """Build onboarding tasks with independent assigned departments and due dates."""
        role_templates = self._resolve_role_templates(department, job_role)
        combined_templates = [*COMMON_ONBOARDING_TASKS, *role_templates]

        tasks: list[GeneratedTask] = []
        for template in combined_templates:
            due = joining_date + timedelta(days=template["due_offset_days"])
            tasks.append(
                GeneratedTask(
                    task_title=template["task_title"],
                    description=f"{template['description']} (Employee: {employee_name})",
                    assigned_department=template["assigned_department"],
                    due_date=due.isoformat(),
                    status="Pending",
                )
            )
        return tasks


# Default generator instance used by the backend.
# Swap this with an LLMTaskGenerator instance in the future.
default_task_generator: TaskGenerator = TemplateTaskGenerator()
