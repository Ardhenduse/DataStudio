import { apiFetch, clearAuthSession, getRefreshToken, saveAuthSession } from "@/lib/api-client";
import type { AuthTokens, HealthResponse, User } from "@/types/api";

export async function signup(payload: {
  name: string;
  email: string;
  password: string;
  confirm_password: string;
}): Promise<AuthTokens> {
  const data = await apiFetch<AuthTokens>("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  saveAuthSession(data.access_token, data.refresh_token, data.user);
  return data;
}

export async function login(payload: {
  email: string;
  password: string;
}): Promise<AuthTokens> {
  const data = await apiFetch<AuthTokens>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  saveAuthSession(data.access_token, data.refresh_token, data.user);
  return data;
}

export async function logout(): Promise<void> {
  const refreshToken = getRefreshToken();
  try {
    await apiFetch("/api/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } finally {
    clearAuthSession();
  }
}

export async function getMe(): Promise<User> {
  return apiFetch<User>("/api/auth/me");
}

export async function getSystemHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/api/health", {}, false);
}
