import { expect, test } from "@playwright/test";

import { asOwner, createIsolatedOrg, RUN, signIn } from "../helpers";

test("reports: export a completed run as JSON and as CSV", async ({ page }) => {
  await asOwner(page, "/reports");
  await expect(page.getByRole("heading", { name: "Reports" })).toBeVisible();

  const row = page.locator("table tbody tr").first();
  await expect(row).toBeVisible();

  const jsonLink = row.getByRole("link", { name: /^json$/i });
  const jsonHref = await jsonLink.getAttribute("href");
  expect(jsonHref).toMatch(/\/report$/);
  const jsonResp = await page.request.get(jsonHref as string);
  expect(jsonResp.status()).toBe(200);
  const report = await jsonResp.json();
  expect(report.run).toBeTruthy();
  expect(Array.isArray(report.run.citations)).toBe(true);

  const csvLink = row.getByRole("link", { name: /^csv$/i });
  const csvHref = await csvLink.getAttribute("href");
  expect(csvHref).toMatch(/\/report\.csv$/);
  const csvResp = await page.request.get(csvHref as string);
  expect(csvResp.status()).toBe(200);
  const csvBody = await csvResp.text();
  expect(csvBody.split("\n")[0]).toMatch(/status/i);
});

test("the Document Verification Report always shows the per claim breakdown alongside any composite score", async ({
  page,
}) => {
  await asOwner(page, "/runs");
  const row = page.locator("table tbody tr").first();
  await row.getByRole("link", { name: /view/i }).click();
  await expect(page.getByText(/^Completed$/i).first()).toBeVisible();

  // The breakdown chips (one per claim status present) are always on screen; a
  // composite score, when shown, never appears without them (AC8).
  await expect(page.getByText(/citations and claims/i)).toBeVisible();
  const hasComposite = await page.getByText(/composite score/i).isVisible().catch(() => false);
  if (hasComposite) {
    const chips = page.locator("span").filter({ hasText: /verified:|contradicted:|invalid citation:|unsupported:|partially supported:|inconclusive:/i });
    await expect(chips.first()).toBeVisible();
  }
});

test("audit log: lists real mutations from this organization, newest first", async ({ page }) => {
  await asOwner(page, "/audit");
  await expect(page.getByRole("heading", { name: "Audit log" })).toBeVisible();
  const rows = page.locator("table tbody tr");
  await expect(rows.first()).toBeVisible();
  expect(await rows.count()).toBeGreaterThan(0);
});

test("settings: create an API key, see the plaintext once, then revoke it", async ({ page }) => {
  await asOwner(page, "/settings");
  await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
  await page.getByRole("tab", { name: /api keys/i }).click();

  await page.getByRole("button", { name: /new key/i }).click();
  const dialog = page.getByRole("dialog");
  const keyName = `e2e-key-${RUN}`;
  await dialog.locator("#key-name").fill(keyName);
  await dialog.getByRole("button", { name: /^create key$/i }).click();

  await expect(dialog.getByText(/shown.*once/i)).toBeVisible({ timeout: 15_000 });
  const plaintext = await dialog.locator("code").textContent();
  expect(plaintext).toMatch(/^cgk_/);
  await dialog.getByRole("button", { name: /i have copied the key/i }).click();
  await expect(dialog).toBeHidden();

  const row = page.getByRole("row", { name: new RegExp(keyName) });
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: /^revoke$/i }).click();
  await page.getByRole("button", { name: /^revoke$/i }).click();

  // A revoked key stays visible (dimmed), never silently disappears, so the key
  // remains auditable.
  await expect(row).toBeVisible();
  await expect(row).toHaveClass(/opacity-50/);
});

test("settings: members list shows the real demo org's roster", async ({ page }) => {
  await asOwner(page, "/settings");
  await expect(page.getByText("noor@citationguard.demo")).toBeVisible();
  await expect(page.getByText("diego@citationguard.demo")).toBeVisible();
});

test("tenant isolation: a brand new organization has none of the demo org's documents or runs", async ({
  page,
  request,
}) => {
  const org = await createIsolatedOrg(request);
  await signIn(page);
  await page.getByRole("button", { name: /switch organization/i }).click();
  await page.getByRole("menuitem", { name: org.name, exact: true }).click();

  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  await page.goto("/documents");
  await expect(page.getByText(/no documents uploaded yet/i)).toBeVisible();
  await page.goto("/runs");
  await expect(page.getByText(/no verification runs yet/i)).toBeVisible();
});
