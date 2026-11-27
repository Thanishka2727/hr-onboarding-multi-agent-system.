import { requestJson } from "./client";

export function fetchEmployees() {
  return requestJson("/api/employees", {}, "Failed to load employees.");
}

export function createEmployee(employee) {
  return requestJson(
    "/api/employees",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(employee),
    },
    "Failed to register employee."
  );
}
