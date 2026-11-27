import { requestJson } from "./client";

export function fetchEmployeeTasks(employeeId) {
  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/tasks`,
    {},
    "Failed to load onboarding tasks."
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
