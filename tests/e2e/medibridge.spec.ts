import { test, expect } from "@playwright/test";

test.describe("MediBridge Core User Journeys", () => {
  test("public landing page renders tagline and demo banner", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("One Patient. One Identity.")).toBeVisible();
    await expect(page.getByText("Synthetic Demo Environment")).toBeVisible();
  });

  test("patient demo login loads dashboard and navigates to AI Health Passport", async ({ page }) => {
    await page.goto("/auth?mode=login");
    await page.getByRole("button", { name: /Patient \(Ananya\)/i }).click();
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByText("MB-ANNY-2026")).toBeVisible();
    await page.getByRole("link", { name: /AI Health Passport/i }).first().click();
    await expect(page).toHaveURL(/\/passport/);
    await expect(page.getByText("Documented Conditions")).toBeVisible();
  });

  test("platform admin portal enforces least-privilege notice", async ({ page }) => {
    await page.goto("/auth?mode=login");
    await page.getByRole("button", { name: /Platform Admin/i }).click();
    await expect(page).toHaveURL(/\/admin/);
    await expect(page.getByText(/Principle of Least Privilege/i)).toBeVisible();
  });
});
