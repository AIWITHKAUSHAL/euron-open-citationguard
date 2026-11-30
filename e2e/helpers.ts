import { type APIRequestContext, expect, type Page } from "@playwright/test";

export const OWNER = {
  email: process.env.E2E_EMAIL || "owner@citationguard.demo",
  password: process.env.E2E_PASSWORD || process.env.CG_DEMO_PASSWORD || "dev-demo-password-not-for-production",
};

export const EDITOR = {
  email: "noor@citationguard.demo",
  password: OWNER.password,
};

export const VIEWER = {
  email: "diego@citationguard.demo",
  password: OWNER.password,
};

/** The demo seed's own organization (see apps/api/src/citationguard/demo/seed.py). */
export const DEMO_ORG_NAME = "Riverside Research";

/** A per-run suffix so suites can run repeatedly against the same demo database. */
export const RUN = process.env.E2E_RUN || Date.now().toString(36).slice(-5);

/** Open the dashboard with the shared owner session from global setup, on the real demo
 * organization regardless of how many isolated organizations earlier runs of the
 * tenant-isolation test (see 04-reports-audit-settings.spec.ts) have left behind under
 * this same owner account. The active organization is a Zustand store persisted to this
 * browser's localStorage, separate from the cookie-only storageState global setup
 * captures, so a fresh context falls back to orgs[0] from the API, sorted by the API's
 * own order, never guaranteed to be the demo org once other organizations exist. Every
 * spec that depends on the demo org's own seeded data (documents, runs, members) must
 * go through this, not a bare page.goto. */
export async function asOwner(page: Page, path = "/"): Promise<void> {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Account menu" })).toBeVisible();
  const switcher = page.getByRole("button", { name: "Switch organization" });
  if (await switcher.isVisible().catch(() => false)) {
    const alreadyActive = await switcher.getByText(DEMO_ORG_NAME, { exact: true }).isVisible().catch(() => false);
    if (!alreadyActive) {
      await switcher.click();
      await page.getByRole("menuitem", { name: DEMO_ORG_NAME, exact: true }).click();
      await expect(switcher).toContainText(DEMO_ORG_NAME);
    }
  }
  if (path !== "/") await page.goto(path);
}

/** Sign in through the real form (for auth tests and other users). */
export async function signIn(page: Page, email = OWNER.email, password = OWNER.password): Promise<void> {
  await page.goto("/login");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
}

/** The active organization's id, read through the real session the current page holds. */
export async function activeOrgId(page: Page): Promise<string> {
  const orgs = await page.evaluate(async () => {
    const r = await fetch("/api/v1/orgs");
    return (await r.json()) as Array<{ id: string; name: string }>;
  });
  const demo = orgs.find((o) => o.name === DEMO_ORG_NAME) ?? orgs[0];
  if (!demo) throw new Error("expected at least one organization for the signed-in owner");
  return demo.id;
}

/** Create a second, genuinely separate organization under the same owner account,
 * through the real POST /api/v1/orgs the dashboard's own org switcher would use once an
 * account belongs to more than one. Used only for tenant isolation (AC10): a brand new
 * org has no documents, runs or citations of its own. */
export async function createIsolatedOrg(request: APIRequestContext): Promise<{ id: string; name: string }> {
  const name = `Isolated Org ${RUN}`;
  const created = await request.post("/api/v1/orgs", {
    data: { name },
    headers: { "x-citationguard-csrf": "1" },
  });
  if (!created.ok()) throw new Error(`could not create a second organization (${created.status()})`);
  const org = (await created.json()) as { id: string; name: string };
  return org;
}
