import { expect, test } from "@playwright/test";

test("public homepage and news navigation render backend-shaped data", async ({
  page,
}) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ status: 401, json: { detail: "Authentication required" } }),
  );
  await page.route("**/api/v1/news?**", (route) =>
    route.fulfill({
      json: {
        items: [
          {
            id: "e2e-1",
            title: "Verified browser fixture story",
            excerpt: "A deterministic API-shaped browser fixture.",
            original_url: "https://publisher.test/e2e",
            publisher: "Fixture News",
            source_slug: "fixture",
            source_category: "politics",
            category: "politics",
            published_at: "2026-11-30T08:00:00Z",
            collected_at: "2026-11-30T08:01:00Z",
            image_url: null,
          },
        ],
        page: 1,
        page_size: 7,
        total: 1,
        pages: 1,
      },
    }),
  );
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /follow the news/i }),
  ).toBeVisible();
  await expect(page.getByText("Verified browser fixture story")).toBeVisible();
  await page.getByRole("link", { name: "Ask AI" }).click();
  await expect(page).toHaveURL(/\/login$/);
});
