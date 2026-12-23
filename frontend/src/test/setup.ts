import "@testing-library/jest-dom/vitest";
import { afterEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import { setSessionCsrfToken } from "../lib/api";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  document.cookie = "ai_news_csrf=; Max-Age=0; path=/";
  localStorage.clear();
  setSessionCsrfToken(undefined);
});
