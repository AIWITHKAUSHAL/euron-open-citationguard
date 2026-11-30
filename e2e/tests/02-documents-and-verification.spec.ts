import { expect, test } from "@playwright/test";

import { asOwner, RUN } from "../helpers";

/**
 * The core journey: upload a document with a genuine mix of a valid DOI, a retracted
 * DOI, and a fabricated (non-resolving) DOI, queue a real verification run against it
 * (the worker claims it through the real Postgres queue, FOR UPDATE SKIP LOCKED), and
 * see citations resolved and claims classified from the mock source and mock judge
 * services, never a stub. The three DOIs match fixtures the mock source service
 * recognizes (see apps/api/src/mocksource/app.py): 10.1000/valid-paper (resolves, with
 * an abstract the claim below genuinely matches), 10.1000/retracted-paper (resolves,
 * flagged retracted), and a syntactically valid but unregistered DOI (404, invalid).
 */
test.describe.serial("upload a document and see it verified", () => {
  const docName = `E2E Citation Mix ${RUN}`;
  const docText = `In a randomized trial of 240 participants, the proposed citation verification method correctly flagged 97 percent of fabricated references (10.1000/valid-paper).

One frequently cited result in this area has since been withdrawn by its authors (10.1000/retracted-paper).

A widely repeated claim attributes a breakthrough result to a paper that does not exist in the citation registry (10.8888/e2e-${RUN}-never-registered).`;

  test("upload, queue a run and watch it complete", async ({ page }) => {
    await asOwner(page, "/documents");
    await expect(page.getByRole("heading", { name: "Documents", exact: true })).toBeVisible();

    await page.getByRole("button", { name: /upload document/i }).click();
    const dialog = page.getByRole("dialog");
    await dialog.locator("#doc-name").fill(docName);
    await dialog.locator("#doc-text").fill(docText);
    await dialog.getByRole("button", { name: /^upload document$/i }).click();
    await expect(dialog).toBeHidden({ timeout: 15_000 });

    // The upload redirects straight to the document detail screen. A document with no
    // runs yet shows two "Verify now" buttons (the page header action and the runs
    // empty state), so target the header one specifically rather than an ambiguous
    // match that times out instead of clicking.
    await expect(page.getByRole("heading", { name: docName })).toBeVisible();
    await page.getByRole("button", { name: /verify now/i }).first().click();

    // Redirected to the new run; poll until the worker claims and finishes it.
    await expect(page).toHaveURL(/\/runs\/[0-9a-f-]+/);
    await expect(page.getByText(/^Completed$/i)).toBeVisible({ timeout: 30_000 });
  });

  test("the run's citations and claims show real resolution and classification", async ({ page }) => {
    await asOwner(page, "/documents");
    await page.getByRole("link", { name: docName }).click();
    await expect(page.getByRole("heading", { name: docName })).toBeVisible();

    // The document detail screen renders two tables, Versions then Verification runs
    // (see document-detail-screen.tsx); only the runs table has a "View" link, so find
    // the row by that link directly rather than "the first table's first row", which
    // silently picks the Versions table's row instead and has no link to click at all.
    await page.getByRole("link", { name: /^view$/i }).first().click();
    await expect(page.getByText(/^Completed$/i)).toBeVisible({ timeout: 30_000 });

    // Three citations extracted: valid, retracted and invalid, never merged. Each
    // citation's status badge only renders once its row is expanded
    // (CollapsibleCitation in claim-card.tsx renders its children, badge included,
    // only while open; only the first row starts open), so every row but the first
    // needs an explicit click before its status is checked, not just its raw text.
    await expect(page.getByText("10.1000/valid-paper")).toBeVisible();
    await expect(page.getByText("10.1000/retracted-paper")).toBeVisible();
    await expect(page.getByText(`10.8888/e2e-${RUN}-never-registered`)).toBeVisible();

    // The valid citation starts expanded: inspect its evidence passage directly.
    await expect(page.getByText("Evidence passage").first()).toBeVisible();

    const retractedRow = page.getByText("10.1000/retracted-paper").locator("..").locator("..");
    await retractedRow.click();
    await expect(page.getByText("Retracted", { exact: true }).first()).toBeVisible();

    // The fabricated citation's claim is settled deterministically: no judge call.
    const invalidRow = page.getByText(`10.8888/e2e-${RUN}-never-registered`).locator("..").locator("..");
    await invalidRow.click();
    await expect(page.getByText("Invalid", { exact: true }).first()).toBeVisible();
    await expect(page.getByText(/settled deterministically/i).first()).toBeVisible();
  });

  test("re-verifying creates a new run version without overwriting the first", async ({ page }) => {
    await asOwner(page, "/documents");
    await page.getByRole("link", { name: docName }).click();
    await expect(page.getByRole("heading", { name: docName })).toBeVisible();
    const documentUrl = page.url();

    const runsTable = page.locator("table").last();
    await expect(runsTable.locator("tbody tr").first()).toBeVisible();
    const runsBefore = await runsTable.locator("tbody tr").count();

    await page.getByRole("button", { name: /^verify now$/i }).click();
    await expect(page).toHaveURL(/\/runs\/[0-9a-f-]+/);
    await expect(page.getByText(/^Completed$/i)).toBeVisible({ timeout: 30_000 });

    // A fresh navigation back to the document detail screen refetches its runs list
    // asynchronously (React Query), so the table can briefly render with zero rows
    // right after goto; wait for it to actually reach the expected new count rather
    // than reading tbody tr immediately.
    await page.goto(documentUrl);
    await expect
      .poll(() => runsTable.locator("tbody tr").count(), { timeout: 15_000 })
      .toBeGreaterThan(runsBefore);
    const runsAfter = await runsTable.locator("tbody tr").count();
    expect(runsAfter).toBeGreaterThan(runsBefore);
  });
});
