export const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const TOKEN_STORAGE_KEY = "hr_onboarding_token";

let unauthorizedHandler = null;

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

function extractErrorMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((err) => err.msg).join(" ");
  }
  return fallback;
}

async function sendAuthenticatedRequest(
  path,
  options = {},
  fallbackError = "Request failed."
) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (response.status === 401 && path !== "/api/auth/login") {
      clearStoredToken();
      if (unauthorizedHandler) {
        unauthorizedHandler();
      }
    }

    const message =
      response.status === 403
        ? "Not allowed"
        : extractErrorMessage(data, fallbackError);
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return response;
}

export async function requestJson(
  path,
  options = {},
  fallbackError = "Request failed."
) {
  const response = await sendAuthenticatedRequest(path, options, fallbackError);
  return response.json().catch(() => null);
}

export async function fetchBlob(path, fallbackError = "Failed to load file.") {
  const response = await sendAuthenticatedRequest(path, {}, fallbackError);
  return response.blob();
}
