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

test("shared settings and sidebar icons hydrate consistently", async ({ page }) => {
  const hydrationWarnings: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error" && /hydration|did not match|hydrated/i.test(message.text())) {
      hydrationWarnings.push(message.text());
    }
  });

  const response = await page.request.get("/settings/account");
  expect(response.ok()).toBe(true);
  const html = await response.text();
  const serverSettingsPath = html.match(
    /<a\b(?=[^>]*href="\/settings")[^>]*>[\s\S]*?<path d="([^"]+)"/,
  )?.[1];
  if (!serverSettingsPath) {
    throw new Error("The server-rendered Settings icon path was not found.");
  }

  const routes = [
    "/settings/account",
    "/settings/organization",
    "/settings/application",
    "/app",
    "/organizations",
  ];
  let expectedSidebarPaths: string[] | undefined;
  for (const route of routes) {
    await page.goto(route);
    const settingsPath = page.locator(
      'nav[aria-label="Primary navigation"] a[href="/settings"] svg path',
    );
    await expect(settingsPath).toHaveAttribute("d", serverSettingsPath);
    const sidebarPaths = await page
      .locator('nav[aria-label="Primary navigation"] a.sidebar__link svg path')
      .evaluateAll((paths) => paths.map((path) => path.getAttribute("d") ?? ""));
    if (expectedSidebarPaths) {
      expect(sidebarPaths).toEqual(expectedSidebarPaths);
    } else {
      expectedSidebarPaths = sidebarPaths;
    }
  }

  expect(hydrationWarnings).toEqual([]);
});

test("mobile navigation opens and exposes finance", async ({ page }, testInfo) => {
  test.skip(!testInfo.project.name.includes("mobile"), "Mobile-only smoke check");
  await page.goto("/organization");
  const menu = page.locator(".topbar__menu");
  expect(page.viewportSize()?.width).toBe(393);
  await expect(menu).toBeVisible();
  await expect(menu).toHaveAccessibleName("Open navigation");
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await expect.poll(() => menu.evaluate((element) => getComputedStyle(element).display))
    .not.toBe("none");
  expect(await page.evaluate(() => matchMedia("(max-width: 760px)").matches)).toBe(true);

  await menu.click();
  await expect(menu).toHaveAccessibleName("Close navigation");
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  const sidebar = page.getByRole("navigation", { name: "Primary navigation" });
  await expect(sidebar).toHaveClass(/sidebar--open/);
  await expect(page.locator(".sidebar-backdrop")).toBeVisible();
  const financeLink = page.getByRole("link", { name: "Finance" });
  await expect(financeLink).toBeVisible();

  await page.locator(".sidebar-backdrop").click({ position: { x: 380, y: 350 } });
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await expect(sidebar).not.toHaveClass(/sidebar--open/);
  await expect(page.locator(".sidebar-backdrop")).toHaveCount(0);

  await menu.click();
  await expect(sidebar).toHaveClass(/sidebar--open/);
  await financeLink.click();
  await expect(page).toHaveURL(/\/organization\/finance$/);
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await expect(page.locator(".sidebar-backdrop")).toHaveCount(0);
});

test("desktop navigation remains visible without the mobile menu", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name.includes("mobile"), "Desktop-only smoke check");
  await page.goto("/organization");

  const menu = page.locator(".topbar__menu");
  await expect(menu).toBeHidden();
  expect(await page.evaluate(() => matchMedia("(max-width: 760px)").matches)).toBe(false);
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await expect(page.locator(".sidebar-backdrop")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Finance" })).toBeVisible();
});
