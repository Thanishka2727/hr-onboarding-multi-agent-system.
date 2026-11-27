import { requestJson } from "./client";

export function fetchEmployeeTasks(employeeId) {
  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/tasks`,
    {},
    "Failed to load onboarding tasks."
  );
}

export function fetchEmployeeProgress(employeeId) {
  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/progress`,
    {},
    "Failed to load onboarding progress."
  );
}

export function fetchDepartmentTasks(department) {
  const query = department
    ? `?department=${encodeURIComponent(department)}`
    : "";
  return requestJson(
    `/api/tasks${query}`,
    {},
    "Failed to load department tasks."
  );
}

export function generateEmployeeTasks(employeeId) {
  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/tasks/generate`,
    {
      method: "POST",
    },
    "Failed to generate onboarding tasks."
  );
}

export function updateTaskStatus(taskId, status) {
  return requestJson(
    `/api/tasks/${taskId}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ status }),
    },
    "Failed to update task status."
  );
}
