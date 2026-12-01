import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/student/summary", (route) => route.fulfill({
    json: {
      timetable: { status: "empty" },
      gpa: { status: "ready", data: 3.42 },
      credits: { status: "ready", data: { earned: 54, required: 120 } },
      graduationProgress: { status: "ready", data: 45 },
    },
  }));
});

test("preferences survive reload and Copilot handles demo prompts", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to English" }).click();
  await page.getByRole("button", { name: "Toggle theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  const opener = page.getByRole("button", { name: "Ask Copilot" });
  await opener.click();
  const dialog = page.getByRole("dialog", { name: "VinhUni Copilot" });
  await dialog.getByRole("button", { name: "Check credit progress" }).click();
  await expect(dialog.getByRole("log")).toContainText("66 credits remaining");
  await dialog.getByRole("textbox", { name: "Message" }).fill("Free text");
  await dialog.getByRole("button", { name: "Send" }).click();
  await expect(dialog.getByRole("log")).toContainText("This demo supports sample questions");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
});

for (const width of [320, 390, 768, 1024, 1440]) {
  test(`dashboard fits a ${width}px viewport`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Tổng quan" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  });
}
