import { requestJson } from "./client";

export function fetchRiskReport() {
  return requestJson(
    "/api/monitoring/risks",
    {},
    "Failed to load onboarding risk report."
  );
}

export function runMonitoringCheck() {
  return requestJson(
    "/api/monitoring/run",
    {
      method: "POST",
    },
    "Failed to run monitoring check."
  );
}

export function fetchAlerts() {
  return requestJson("/api/alerts", {}, "Failed to load alerts.");
}

export function fetchAuditLogs(limit = 20) {
  return requestJson(
    `/api/audit?limit=${limit}`,
    {},
    "Failed to load audit log."
  );
}
