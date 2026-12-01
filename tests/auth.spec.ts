import { expect, test } from "@playwright/test";

test("student sees assigned data and browser history hides it after sign-out", async ({ page }) => {
  let signedIn = false;

  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/login")) {
      signedIn = true;
      return route.fulfill({ json: { role: "student" } });
    }
    if (path.endsWith("/logout")) {
      signedIn = false;
      return route.fulfill({ status: 204 });
    }
    if (path.endsWith("/student/summary") && signedIn) {
      return route.fulfill({
        json: {
          timetable: { status: "ready", data: [
            { weekday: 1, start: "08:00", end: "09:40", course: "SV-OWN", location: "A2" },
          ] },
          gpa: { status: "ready", data: 2.85 },
          credits: { status: "empty" },
          graduationProgress: { status: "empty" },
        },
      });
    }
    return route.fulfill({ status: 401, json: { code: "unauthenticated" } });
  });

  await page.goto("/");
  await expect(page).toHaveURL(/\/sign-in$/);
  await page.getByRole("button", { name: "Switch to English" }).click();
  await page.getByLabel("Student ID or email").fill("SV002");
  await page.getByLabel("Password").fill("synthetic-password");
  await page.getByLabel("Password").press("Enter");
  await expect(page.getByText("SV-OWN", { exact: true })).toBeVisible();
  await page.goto("/sign-in");
  await page.goBack();
  await expect(page.getByText("SV-OWN", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/sign-in$/);
  await page.goto("/");
  await expect(page).toHaveURL(/\/sign-in$/);
  await expect(page.getByText("SV-OWN", { exact: true })).toHaveCount(0);
});

test("sign-in fields stay disabled without JavaScript", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  try {
    const page = await context.newPage();
    await page.goto("/sign-in");
    await expect(page.locator("form")).toHaveAttribute("method", "post");
    await expect(page.locator("#identifier")).toBeDisabled();
    await expect(page.locator("#password")).toBeDisabled();
    await expect(page).toHaveURL(/\/sign-in$/);
  } finally {
    await context.close();
  }
});

const privateSummary = {
  timetable: { status: "empty" },
  gpa: { status: "ready", data: 3.42 },
  credits: { status: "empty" },
  graduationProgress: { status: "empty" },
};

test("logout hides private data in another tab", async ({ context, page }) => {
  await context.route("**/api/v1/student/summary", (route) =>
    route.fulfill({ json: privateSummary }),
  );
  await context.route("**/api/v1/auth/logout", (route) => route.fulfill({ status: 204 }));
  const other = await context.newPage();
  await other.goto("/");
  await expect(other.getByRole("heading", { name: "Tổng quan" })).toBeVisible();
  await page.goto("/");
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(other).toHaveURL(/\/sign-in$/);
  await expect(other.getByText("3,42", { exact: false })).toHaveCount(0);
});

test("refresh conflict waits for a rotation taking longer than 300 ms", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "locks", { value: undefined });
  });
  let completion = Infinity;
  await page.route("**/api/v1/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/refresh")) {
      completion = Date.now() + 650;
      return route.fulfill({ status: 409, json: { code: "refresh_conflict" } });
    }
    if (Date.now() < completion) {
      return route.fulfill({ status: 401, json: { code: "unauthenticated" } });
    }
    return route.fulfill({ json: path.endsWith("/me") ? { role: "student" } : privateSummary });
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Tổng quan" })).toBeVisible();
  await expect(page).toHaveURL(/\/$/);
});
