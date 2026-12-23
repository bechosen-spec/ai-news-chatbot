import { expect, test } from "@playwright/test";

test("reader, grounded chat, logout, and admin correction use real FastAPI", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "speechSynthesis", {
      configurable: true,
      value: { cancel() {}, speak() {}, pause() {}, resume() {} },
    });
  });
  await page.goto("/");
  await expect(
    page.getByText("Assembly debates digital economy bill"),
  ).toBeVisible();
  await page.getByText("Assembly debates digital economy bill").first().click();
  await expect(
    page.getByText(/publisher-provided RSS metadata/i),
  ).toBeVisible();
  await page.getByRole("link", { name: /Ask AI about this article/i }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.getByRole("link", { name: "Create an account" }).click();
  await page.getByLabel("Display name").fill("Browser Reader");
  await page.getByLabel("Email").fill("browser-reader@example.test");
  await page.getByLabel(/^Password/).fill("browser reader secure password");
  await page
    .getByLabel("Confirm password")
    .fill("browser reader secure password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("heading", { name: "Your profile" }),
  ).toBeVisible();

  await page.goto("/news");
  await page
    .getByPlaceholder("Search titles and excerpts")
    .fill("digital economy");
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(page.getByText("1 result")).toBeVisible();
  await page.getByText("Assembly debates digital economy bill").click();
  await page.getByRole("link", { name: /Ask AI about this article/i }).click();
  await page
    .getByLabel("Ask a question")
    .fill("What happened in this excerpt?");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(
    page.getByText(/lawmakers debated technology policy/i),
  ).toBeVisible();
  await expect(page.getByText("S1")).toBeVisible();
  await expect(page.getByText(/short publisher excerpt/i)).toBeVisible();
  const playback = page.getByRole("button", { name: "Play answer" });
  if (await playback.count()) {
    await playback.click();
    await page.getByRole("button", { name: "Pause answer" }).click();
    await page.getByRole("button", { name: "Resume answer" }).click();
    await page.getByRole("button", { name: "Stop answer" }).click();
  } else {
    await expect(page.getByText(/speech playback unavailable/i)).toBeVisible();
  }
  await page.getByLabel("Ask a question").fill("Where did this happen?");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(page.getByText("Where did this happen?")).toBeVisible();

  await page.getByRole("link", { name: /Browser Reader/ }).click();
  await page
    .getByLabel("Current password")
    .fill("browser reader secure password");
  await page
    .getByLabel(/New password/)
    .fill("browser reader replacement password");
  await page.getByRole("button", { name: "Update password" }).click();
  await expect(page.getByText(/other sessions were signed out/i)).toBeVisible();
  await page.locator("main").getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel("Email").fill("browser-admin@example.test");
  await page.getByLabel("Password").fill("browser test admin password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(
    page.getByRole("heading", { name: "Your profile" }),
  ).toBeVisible();
  await page.goto("/admin/news");
  await expect(
    page.getByText("Assembly debates digital economy bill"),
  ).toBeVisible();
  await page.getByText("Source metadata").click();
  await expect(page.getByText(/e2e-article-guid/)).toBeVisible();
  await page.getByRole("combobox").selectOption("tech");
  await page.getByLabel("Save category").click();
  await page.goto("/news");
  await page.getByText("Assembly debates digital economy bill").click();
  await expect(page.getByText(/tech · Fixture News/i)).toBeVisible();
  await page.goto("/admin");
  await expect(page.getByText("Chat provider: configured")).toBeVisible();
});
