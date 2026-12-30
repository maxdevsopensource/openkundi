import { expect, test } from "@playwright/test";

test("public login remains accessible", async ({ page }) => {
  await page.goto("/login");
  await expect(page).toHaveTitle(/OpenKundi|Login/i);
  await expect(page.getByRole("heading", { name: /welcome|sign in/i })).toBeVisible();
});

test("finance workspace renders a permission-safe state", async ({ page }) => {
  await page.goto("/organization/finance");
  await expect(page.getByRole("heading", { name: "Choose an organization" })).toBeVisible();
  await expect(page.getByText(/select an organization before viewing financial records/i)).toBeVisible();
});

test("mobile navigation opens and exposes finance", async ({ page }, testInfo) => {
  test.skip(!testInfo.project.name.includes("mobile"), "Mobile-only smoke check");
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  const menu = page.getByRole("button", { name: "Open navigation" });
  await expect(menu).toBeVisible();
  await menu.click();
  await expect(page.getByRole("button", { name: "Close navigation", expanded: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Finance" })).toBeVisible();
});
