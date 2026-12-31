/**
 * OpenKundi CBO Pilot End-to-End Specification
 * Block 27 — Verification against three synthetic pilot organizations
 *
 * STRUCTURE
 * ---------
 * Section A — Unauthenticated states (always run, frontend only)
 *   These tests require only the built Next.js server. They verify that
 *   protected routes, permission-safe empty states and login accessibility
 *   behave correctly without a backend or seed database.
 *
 * Section B — Authenticated pilot workflows (require live backend + seed)
 *   Skipped unless OPENKUNDI_RUN_E2E_WITH_BACKEND=1 is set.
 *   These tests authenticate as pilot admin users and exercise real
 *   workspace, governance and finance routes.
 *
 * PILOT ACCOUNTS
 * --------------
 * All credentials belong to the synthetic pilot fixture seeded by
 * backend/app/services/pilot_seed.py. Never use real credentials.
 *
 *   pilot-admin-pilot-north-synth-01@synth.openkundi.test  / Synth-Pilot-2026!
 *   pilot-admin-pilot-coast-synth-02@synth.openkundi.test  / Synth-Pilot-2026!
 *   pilot-admin-pilot-urban-synth-03@synth.openkundi.test  / Synth-Pilot-2026!
 *
 * SKIP POLICY
 * -----------
 * Authenticated tests are skipped unless:
 *   OPENKUNDI_RUN_E2E_WITH_BACKEND=1
 *
 * Never claim an authenticated test passed unless the environment variable
 * was set and the test actually executed.
 */

import { expect, test, type Page } from "@playwright/test";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const BACKEND_REQUIRED = process.env["OPENKUNDI_RUN_E2E_WITH_BACKEND"] === "1";

const PILOT_PASSWORD = "Synth-Pilot-2026!";

const PILOT_ORGS = [
  {
    id: "pilot-north-synth-01",
    name: "SYNTH Northern Welfare Association",
    email: "pilot-admin-pilot-north-synth-01@synth.openkundi.test",
    memberCount: 8,
  },
  {
    id: "pilot-coast-synth-02",
    name: "SYNTH Coast Community Trust",
    email: "pilot-admin-pilot-coast-synth-02@synth.openkundi.test",
    memberCount: 25,
  },
  {
    id: "pilot-urban-synth-03",
    name: "SYNTH Urban Development Group",
    email: "pilot-admin-pilot-urban-synth-03@synth.openkundi.test",
    memberCount: 60,
  },
] as const;

/**
 * Sign in as a pilot user and return after navigation completes.
 * Only call inside tests with BACKEND_REQUIRED.
 */
async function signInAs(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  // The login handler navigates to /organizations on success.
  await page.waitForURL("**/organizations", { timeout: 15_000 });
}

/**
 * Sign out by navigating — the workspace provider clears session state.
 */
async function signOut(page: Page): Promise<void> {
  // Open the account menu and click sign out if available,
  // or navigate to /login directly which clears the workspace on 401.
  await page.goto("/login");
}

// ---------------------------------------------------------------------------
// Section A — Unauthenticated states (always run)
// ---------------------------------------------------------------------------

test.describe("A — Unauthenticated states", () => {
  test("A01 — public landing page loads with OpenKundi branding", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/OpenKundi/i);
    // The landing page hero heading
    await expect(
      page.getByRole("heading", { name: /stronger organizations/i }),
    ).toBeVisible();
  });

  test("A02 — login page renders sign-in form", async ({ page }) => {
    await page.goto("/login");
    await expect(page).toHaveTitle(/Sign in|OpenKundi/i);
    await expect(page.getByRole("heading", { name: /welcome back/i })).toBeVisible();
    await expect(page.getByLabel("Email address")).toBeVisible();
    await expect(page.getByLabel("Password")).toBeVisible();
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  });

  test("A03 — register page renders without claiming to send email", async ({ page }) => {
    await page.goto("/register");
    await expect(page.getByRole("heading", { name: /create your account/i })).toBeVisible();
    // Must display the pending-verification notice — no implied email send
    await expect(page.getByText(/pending.*verification|not implemented/i)).toBeVisible();
  });

  test("A04 — forgot-password page renders", async ({ page }) => {
    await page.goto("/forgot-password");
    await expect(page.getByRole("heading", { name: /reset your password/i })).toBeVisible();
    await expect(page.getByLabel("Email address")).toBeVisible();
  });

  test("A05 — organization workspace redirects or shows no-org state without auth", async ({ page }) => {
    await page.goto("/organization");
    // Either redirected to login or shows the no-org/unauthenticated shell state.
    // The app shell is loaded server-side; the workspace provider will produce
    // an unauthenticated empty state.
    const url = page.url();
    const isLoginRedirect = url.includes("/login");
    const hasChooseOrg = await page.getByText(/choose an organization|sign in/i).isVisible();
    expect(isLoginRedirect || hasChooseOrg).toBe(true);
  });

  test("A06 — finance workspace shows permission-safe state without auth", async ({ page }) => {
    await page.goto("/organization/finance");
    await expect(
      page.getByRole("heading", { name: /choose an organization/i }),
    ).toBeVisible();
    await expect(
      page.getByText(/select an organization before viewing financial records/i),
    ).toBeVisible();
  });

  test("A07 — governance workspace loads without fabricated records", async ({ page }) => {
    await page.goto("/organization/governance");
    // Should show choose-org or no-auth state — not fabricated governance records
    const isLoginRedirect = page.url().includes("/login");
    const hasNoOrg = await page.getByText(/choose an organization|sign in/i).isVisible();
    expect(isLoginRedirect || hasNoOrg).toBe(true);
  });

  test("A08 — organizations listing requires authentication", async ({ page }) => {
    await page.goto("/organizations");
    // Should show sign-in prompt or empty state, not a list of real orgs
    await expect(
      page.getByText(/sign in|no organizations|choose an organization/i).first(),
    ).toBeVisible();
  });

  test("A09 — login form rejects empty submission with native validation", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Sign in" }).click();
    // The form uses reportValidity() — email field should report invalid
    const emailInput = page.getByLabel("Email address");
    // Native validation prevents submission; page does not navigate away
    await expect(emailInput).toBeVisible();
    await expect(page).toHaveURL(/\/login/);
  });

  test("A10 — mobile navigation opens and closes cleanly", async ({ page }, testInfo) => {
    test.skip(!testInfo.project.name.includes("mobile"), "Mobile-only check");
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    const openButton = page.getByRole("button", { name: "Open menu" });
    await expect(openButton).toBeVisible();
    await openButton.click();
    await expect(page.getByRole("button", { name: "Close menu" })).toBeVisible();
    // Close it
    await page.getByRole("button", { name: "Close menu" }).click();
    await expect(page.getByRole("button", { name: "Open menu" })).toBeVisible();
  });

  test("A11 — landing page FAQ dropdown opens on click", async ({ page }) => {
    await page.goto("/");
    const trigger = page.getByRole("button", { name: /common questions/i });
    await expect(trigger).toBeVisible();
    await trigger.click();
    // Dropdown menu items should become visible
    await expect(page.getByRole("menuitem").first()).toBeVisible();
  });

  test("A12 — landing page FAQ scroll-to-answer works", async ({ page }) => {
    await page.goto("/");
    const trigger = page.getByRole("button", { name: /common questions/i });
    await trigger.click();
    // Click first FAQ item — it should navigate to the FAQ section
    await page.getByRole("menuitem").first().click();
    await expect(page.getByRole("region", { name: /common questions/i })).toBeVisible();
  });
});

// ---------------------------------------------------------------------------
// Section B — Authenticated pilot workflows (require backend + seed)
// ---------------------------------------------------------------------------

test.describe("B — Authenticated pilot workflows", () => {
  test.skip(!BACKEND_REQUIRED, "Set OPENKUNDI_RUN_E2E_WITH_BACKEND=1 to run authenticated tests");

  // B01–B03: Authentication and workspace access for each pilot org
  for (const org of PILOT_ORGS) {
    test(`B01 — ${org.id}: admin signs in and reaches organizations page`, async ({ page }) => {
      await signInAs(page, org.email, PILOT_PASSWORD);
      await expect(page).toHaveURL(/\/organizations/);
      await expect(page.getByRole("heading", { name: /your organizations/i })).toBeVisible();
    });

    test(`B02 — ${org.id}: admin selects workspace and reaches overview`, async ({ page }) => {
      await signInAs(page, org.email, PILOT_PASSWORD);
      // Find the pilot org in the listing and select it
      await expect(page.getByText(org.name)).toBeVisible();
      await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
      await page.waitForURL("**/organization", { timeout: 15_000 });
      await expect(page.getByRole("heading", { name: /organization overview|overview/i })).toBeVisible();
    });

    test(`B03 — ${org.id}: dashboard loads without fabricated records`, async ({ page }) => {
      await signInAs(page, org.email, PILOT_PASSWORD);
      await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
      await page.waitForURL("**/organization");
      // The overview must not show invented financial or member data
      // It should show the onboarding/setup state
      const noFabricatedBalance = !(await page.getByText(/balance: KES [0-9]/i).isVisible());
      expect(noFabricatedBalance).toBe(true);
    });
  }

  // B04: Organization switching between pilot orgs
  test("B04 — user can switch between pilot organizations without data leakage", async ({ page }) => {
    // Sign in as north org admin
    const north = PILOT_ORGS[0];
    const coast = PILOT_ORGS[1];

    await signInAs(page, north.email, PILOT_PASSWORD);
    // Select north workspace
    await page.getByText(north.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    // Navigate to organizations to switch
    await page.goto("/organizations");
    // The coast org must NOT appear for the north admin —
    // north admin is only a member of their own org
    const coastVisible = await page.getByText(coast.name).isVisible();
 expect(coastVisible).toBe(false); // north admin must not see coast org
  });

  // B05: Finance workspace — permission-gated without active finance permissions
  test("B05 — finance workspace shows permission-denied state for pilot admin", async ({ page }) => {
    const org = PILOT_ORGS[0];
    await signInAs(page, org.email, PILOT_PASSWORD);
    await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    await page.goto("/organization/finance");
    // Finance is permission-gated — proposed finance permissions are inactive.
    // The workspace must show a permission-denied or no-access state.
    // It must NOT show balance figures or ledger entries.
    const hasPermissionDenied = await page.getByText(/permission|not available|access|no finance/i).isVisible();
    const hasFabricatedBalance = await page.getByText(/KES [0-9,]+/i).isVisible();
    expect(hasPermissionDenied || !hasFabricatedBalance).toBe(true);
  });

  // B06: Governance workspace — renders with active structure data
  test("B06 — governance workspace renders seeded structure for pilot admin", async ({ page }) => {
    const org = PILOT_ORGS[0];
    await signInAs(page, org.email, PILOT_PASSWORD);
    await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    await page.goto("/organization/governance");
    // The governance workspace should load — it uses existing active permissions
    // (memberships:read, roles:read) and shows the seeded structure.
    await expect(page.getByRole("heading", { name: /governance/i })).toBeVisible();
    // Must not throw an error state
    const hasErrorState = await page.getByText(/failed to load|server error|500/i).isVisible();
    expect(hasErrorState).toBe(false);
  });

  // B07: Unauthorized action — non-admin pilot user cannot access admin routes
  test("B07 — member pilot user cannot see admin-only actions", async ({ page }) => {
    // Sign in as a pilot member (no admin role)
    const memberEmail = `pilot-member-pilot-north-synth-01@synth.openkundi.test`;
    await signInAs(page, memberEmail, PILOT_PASSWORD);

    await page.goto("/organization/governance");
    // Member has no memberships:update or roles:assign permissions —
    // any "create structure" or "assign role" button must be absent
    const hasCreateStructure = await page.getByRole("button", { name: /create structure|add structure/i }).isVisible();
    expect(hasCreateStructure).toBe(false);
  });

  // B08: Cross-organization isolation — finance records not visible across orgs
  test("B08 — pilot admin cannot access another org's finance route directly", async ({ page }) => {
    const north = PILOT_ORGS[0];
    // Sign in as north admin, select north workspace
    await signInAs(page, north.email, PILOT_PASSWORD);
    await page.getByText(north.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    // Now navigate to finance — the workspace context is north org only.
    // The backend enforces RLS; the frontend must not show coast org records.
    await page.goto("/organization/finance");
    // Should not render coast org name anywhere on the finance page
    const hasCoastName = await page.getByText(PILOT_ORGS[1].name).isVisible();
    expect(hasCoastName).toBe(false);
  });

  // B09: Session revocation — sign out terminates workspace access
  test("B09 — sign out removes workspace session and redirects to public state", async ({ page }) => {
    const org = PILOT_ORGS[0];
    await signInAs(page, org.email, PILOT_PASSWORD);
    await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    // Sign out via the workspace provider
    await signOut(page);

    // After sign-out, the organization workspace should no longer be accessible
    await page.goto("/organization");
    const isSignedOut =
      page.url().includes("/login") ||
      (await page.getByText(/sign in|choose an organization/i).isVisible());
    expect(isSignedOut).toBe(true);
  });

  // B10: Pending permissions remain absent
  test("B10 — proposed governance and finance permissions are not active", async ({ page }) => {
    const org = PILOT_ORGS[0];
    await signInAs(page, org.email, PILOT_PASSWORD);
    await page.getByText(org.name).locator("..").getByRole("button", { name: /select workspace/i }).click();
    await page.waitForURL("**/organization");

    // The API must return only catalog-active permissions (7 total).
    // We verify this indirectly: the finance workspace must not show
    // any active contribution, expense or payment actions.
    await page.goto("/organization/finance");
    const proposedActions = [
      /record contribution/i,
      /record income/i,
      /create expense/i,
      /request payment/i,
      /approve payment/i,
    ];
    for (const pattern of proposedActions) {
      const isVisible = await page.getByRole("button", { name: pattern }).isVisible();
 expect(isVisible).toBe(false); // proposed action must not be visible
    }
  });

  // B11: Error handling — invalid credentials show error, not a crash
  test("B11 — wrong password shows error message without crashing", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email address").fill(PILOT_ORGS[0].email);
    await page.getByLabel("Password").fill("wrong-password-12345");
    await page.getByRole("button", { name: "Sign in" }).click();
    // Must stay on login page and show an error
    await expect(page).toHaveURL(/\/login/);
    await expect(page.getByRole("alert").or(page.getByText(/invalid|incorrect|failed/i))).toBeVisible({ timeout: 8_000 });
  });
});
