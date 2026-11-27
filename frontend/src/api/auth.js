import { requestJson } from "./client";

export function loginUser(email, password) {
  return requestJson(
    "/api/auth/login",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email, password }),
    },
    "Invalid email or password."
  );
}

export function fetchCurrentUser() {
  return requestJson("/api/auth/me", {}, "Failed to verify session.");
}
