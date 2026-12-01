import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("admin imports a CSV and the student activates and signs in", async ({ page, browser, baseURL }) => {
  const adminPassword = process.env.CAMPUS_E2E_ADMIN_PASSWORD;
  const studentId = `CSV-${randomUUID().slice(0, 8)}`;
  const email = `${studentId.toLowerCase()}@campus.example`;
  const password = "synthetic-activation-password";
  const token = "a".repeat(43);
  const row = { line: 2, studentId, email, reason: null };
  let activated = false;

  async function mock() {
    await page.context().route("**/api/v1/**", async (route) => {
      const endpoint = new URL(route.request().url()).pathname;
      if (endpoint.endsWith("/login")) return route.fulfill({ json: { role: "admin" } });
      if (endpoint.endsWith("/admin/home")) return route.fulfill({ status: 204 });
      if (endpoint.endsWith("/preview")) return route.fulfill({
        json: { counts: { ready: 1, existing: 0, rejected: 0 }, rows: [{ ...row, status: "ready" }] },
      });
      if (endpoint.endsWith("/confirm")) return route.fulfill({
        json: {
          counts: { created: 1, existing: 0, rejected: 0 }, batchId: "batch",
          rows: [{ ...row, accountId: "account", status: "created" }],
        },
      });
      if (endpoint.endsWith("/admin/activation")) return route.fulfill({ json: { link: `${baseURL}/activate#${token}` } });
      return route.fulfill({ status: 401, json: { code: "unauthenticated" } });
    });
  }

  if (!adminPassword) await mock();
  await page.addInitScript(() => localStorage.setItem("campus-theme", "dark"));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/sign-in");
  await page.getByRole("button", { name: "Switch to English" }).click();
  await page.getByLabel("Student ID or email").fill("admin@campus.example");
  await page.getByLabel("Password").fill(adminPassword ?? password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Import student accounts" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Chuyển sang tiếng Việt" }).click();
  await expect(page.getByRole("heading", { name: "Nhập tài khoản sinh viên" })).toBeVisible();
  await page.getByRole("button", { name: "Switch to English" }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download CSV template" }).click();
  expect((await downloaded).suggestedFilename()).toBe("students.csv");
  await page.getByLabel("UTF-8 CSV file").setInputFiles({
    name: "students.csv", mimeType: "text/csv", buffer: Buffer.from(`\ufeffstudent_id,email\n${studentId},${email}\n\n`),
  });
  const preview = page.getByRole("button", { name: "Preview CSV" });
  await page.getByLabel("UTF-8 CSV file").focus();
  await page.keyboard.press("Tab");
  await expect(preview).toBeFocused();
  await expect(preview).toHaveCSS("outline-width", "3px");
  await expect(preview).toHaveCSS("transition-duration", "0s");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("cell", { name: "Ready to create" })).toBeVisible();
  await page.getByRole("button", { name: "Confirm import" }).press("Enter");
  await expect(page.getByText("Created 1", { exact: false })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole("button", { name: "Issue activation link" }).press("Enter");
  const link = page.getByLabel("Demo activation link", { exact: true });
  await expect(link).toHaveValue(/\/activate#[a-zA-Z0-9_-]{43}$/);
  const activationUrl = await link.inputValue();

  const student = await browser.newContext({ baseURL, viewport: { width: 320, height: 760 } });
  try {
    if (!adminPassword) await student.route("**/api/v1/**", async (route) => {
      const endpoint = new URL(route.request().url()).pathname;
      if (endpoint.endsWith("/activate")) {
        expect(route.request().postDataJSON()).toEqual({ token, password });
        activated = true;
        return route.fulfill({ status: 204 });
      }
      if (endpoint.endsWith("/login") && activated) return route.fulfill({ json: { role: "student" } });
      if (endpoint.endsWith("/student/summary") && activated) return route.fulfill({
        json: {
          timetable: { status: "empty" }, gpa: { status: "empty" },
          credits: { status: "empty" }, graduationProgress: { status: "empty" },
        },
      });
      return route.fulfill({ status: 401, json: { code: "unauthenticated" } });
    });
    const studentPage = await student.newPage();
    await studentPage.goto(activationUrl);
    await studentPage.getByRole("button", { name: "Switch to English" }).click();
    await expect(studentPage.getByRole("heading", { name: "Activate account" })).toBeVisible();
    await studentPage.getByRole("button", { name: "Chuyển sang tiếng Việt" }).click();
    expect(await studentPage.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
    await studentPage.getByLabel("Đặt mật khẩu", { exact: false }).fill(password);
    await studentPage.getByRole("button", { name: "Kích hoạt tài khoản" }).press("Enter");
    await expect(studentPage.getByText("Tài khoản đã được kích hoạt.", { exact: false })).toBeVisible();
    await expect(studentPage).toHaveURL(/\/activate$/);
    await studentPage.getByRole("link", { name: "Đăng nhập" }).click();
    await studentPage.getByLabel("Mã sinh viên hoặc email").fill(studentId);
    await studentPage.getByLabel("Mật khẩu").fill(password);
    await studentPage.getByRole("button", { name: "Đăng nhập" }).press("Enter");
    await expect(studentPage.getByRole("heading", { name: "Tổng quan" })).toBeVisible();
    if (adminPassword) {
      const raceId = `${studentId}-race`;
      const origin = new URL(activationUrl).origin;
      const headers = { origin, "content-type": "text/csv" };
      const data = `student_id,email\n${raceId},${raceId.toLowerCase()}@campus.example\n`;
      const confirmations = await Promise.all(Array.from({ length: 2 }, () => page.request.post(
        "/api/v1/admin/student-import/confirm", { headers, data },
      )));
      expect(confirmations.map((response) => response.status())).toEqual([200, 200]);
      const results = await Promise.all(confirmations.map((response) => response.json()));
      expect(results.map((result) => result.counts.created).sort()).toEqual([0, 1]);
      const issuance = await page.request.post("/api/v1/admin/activation", {
        headers: { origin }, data: { accountId: results[0].rows[0].accountId },
      });
      expect(issuance.status()).toBe(200);
      const raceToken = new URL((await issuance.json()).link).hash.slice(1);
      const attempts = await Promise.all(Array.from({ length: 2 }, () => student.request.post(
        "/api/v1/auth/activate", { headers: { origin }, data: { token: raceToken, password } },
      )));
      expect(attempts.map((response) => response.status()).sort()).toEqual([204, 409]);
    }
  } finally {
    await student.close();
  }
});
