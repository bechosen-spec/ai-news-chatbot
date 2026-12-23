import type { AuthResponse, ChatResponse, PaginatedArticles } from "../types";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/$/, "");
const CSRF_COOKIE_NAME =
  import.meta.env.VITE_CSRF_COOKIE_NAME || "ai_news_csrf";
let sessionCsrfToken: string | undefined;

export function setSessionCsrfToken(token: string | undefined) {
  sessionCsrfToken = token;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

function csrfToken(): string | undefined {
  const escapedName = CSRF_COOKIE_NAME.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(
    new RegExp(`(?:^|; )${escapedName}=([^;]*)`),
  );
  return match ? decodeURIComponent(match[1]) : undefined;
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
  validate?: (value: unknown) => T,
): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers);
  if (options.body) headers.set("Content-Type", "application/json");
  const csrf = sessionCsrfToken || csrfToken();
  if (csrf && !["GET", "HEAD", "OPTIONS"].includes(method))
    headers.set("X-CSRF-Token", csrf);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      /* no JSON */
    }
    throw new ApiError(response.status, message);
  }
  if (response.status === 204) return undefined as T;
  const value: unknown = await response.json();
  return validate ? validate(value) : (value as T);
}

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;
export function validateArticles(value: unknown): PaginatedArticles {
  if (
    !object(value) ||
    !Array.isArray(value.items) ||
    typeof value.total !== "number" ||
    typeof value.page !== "number"
  )
    throw new Error("Invalid news response");
  return value as unknown as PaginatedArticles;
}
export function validateAuth(value: unknown): AuthResponse {
  if (
    !object(value) ||
    !object(value.user) ||
    typeof value.user.email !== "string" ||
    !Array.isArray(value.user.roles) ||
    typeof value.csrf_token !== "string"
  )
    throw new Error("Invalid authentication response");
  return value as unknown as AuthResponse;
}
export function validateCsrf(value: unknown): { csrf_token: string } {
  if (!object(value) || typeof value.csrf_token !== "string")
    throw new Error("Invalid CSRF bootstrap response");
  return { csrf_token: value.csrf_token };
}
export function validateChat(value: unknown): ChatResponse {
  if (
    !object(value) ||
    typeof value.answer !== "string" ||
    !Array.isArray(value.citations) ||
    !Array.isArray(value.limitations) ||
    typeof value.conversation_id !== "string"
  )
    throw new Error("Invalid chat response");
  return value as unknown as ChatResponse;
}
