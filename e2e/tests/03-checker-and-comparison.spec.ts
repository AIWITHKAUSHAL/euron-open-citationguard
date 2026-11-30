import { expect, test } from "@playwright/test";

import { asOwner } from "../helpers";

test("citation checker: verify a single DOI ad hoc, no document upload needed", async ({ page }) => {
  await asOwner(page, "/checker");
  await expect(page.getByRole("heading", { name: "Citation checker" })).toBeVisible();

  await page.locator("#checker-input").fill("10.1000/valid-paper");
  await page.getByRole("button", { name: /^check$/i }).click();

  await expect(page.getByText(/^Completed$/i)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Valid", { exact: true }).first()).toBeVisible();
});

test("citation checker: a fabricated DOI resolves to invalid, not a crash", async ({ page }) => {
  await asOwner(page, "/checker");
  await page.locator("#checker-input").fill("10.7777/no-such-record-ever");
  await page.getByRole("button", { name: /^check$/i }).click();
  await expect(page.getByText(/^Completed$/i)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Invalid", { exact: true }).first()).toBeVisible();
});

test("checker: a malformed entry is rejected before it is ever queued", async ({ page }) => {
  await asOwner(page, "/checker");
  await page.locator("#checker-input").fill("not a doi or a url");
  await page.getByRole("button", { name: /^check$/i }).click();
  await expect(page.getByText(/enter a doi.*or a url/i)).toBeVisible();
});

test("a judge reveal shows the raw prompt and response for a judged claim", async ({ page }) => {
  // The demo seed's own document (never the e2e suite's own uploads, nor the small
  // reusable documents the Citation Checker creates behind the scenes for its ad hoc
  // checks, both of which also show up as "completed" runs under this same org by the
  // time this test runs) has a judge-scored claim: the contradicted citation compares a
  // numeric claim against the mock source's abstract. Found by going through the demo
  // document's own versions and runs, the same filter the dashboard itself uses
  // (useRunsForDocument), never by picking the first "completed" run in the org's list,
  // which is no longer reliably this one once other completed runs exist.
  await asOwner(page, "/runs");
  await expect(page.getByRole("heading", { name: "Verification runs" })).toBeVisible();

  const orgId = await page.evaluate(async () => {
    const orgs = (await (await fetch("/api/v1/orgs")).json()) as Array<{ id: string; name: string }>;
    return orgs.find((o) => o.name === "Riverside Research")?.id ?? orgs[0]?.id;
  });
  const completed = await page.evaluate(async (id) => {
    const DEMO_DOC_NAME = "A Survey of Automated Citation Verification";
    const docs = (await (await fetch(`/api/v1/orgs/${id}/documents`)).json()) as Array<{
      id: string;
      name: string;
    }>;
    const demoDoc = docs.find((d) => d.name === DEMO_DOC_NAME);
    if (!demoDoc) return null;
    const versions = (await (
      await fetch(`/api/v1/orgs/${id}/documents/${demoDoc.id}/versions`)
    ).json()) as Array<{ id: string }>;
    const versionIds = new Set(versions.map((v) => v.id));
    const runs = (await (await fetch(`/api/v1/orgs/${id}/runs`)).json()) as Array<{
      id: string;
      status: string;
      document_version_id: string;
    }>;
    return runs.find((r) => r.status === "completed" && versionIds.has(r.document_version_id)) ?? null;
  }, orgId);
  expect(completed, "expected at least one completed run on the demo seed's own document").toBeTruthy();

  // Find which citation actually has a judge-scored claim from the run's own detail
  // (not by expanding every row in the browser and checking): every ClaimCard with a
  // judge_call mounts its own base-ui Dialog (claim-card.tsx), even while closed, and
  // expanding more than one citation row at a time stacks up more than one of these,
  // which base-ui can leave briefly inert mid exit-animation and which then
  // intercepts a later click (the same quirk AgentEval's own e2e suite documents for
  // its select popups). Expanding exactly the one row that has a judge call avoids
  // ever creating that situation.
  const detail = await page.evaluate(
    async ([id, runId]) => {
      const r = await fetch(`/api/v1/orgs/${id}/runs/${runId}`);
      return (await r.json()) as {
        citations: Array<{ raw_text: string; claims: Array<{ judge_call: unknown }> }>;
      };
    },
    [orgId, completed!.id] as const,
  );
  const judgedCitation = detail.citations.find((c) => c.claims.some((cl) => cl.judge_call));
  expect(judgedCitation, "expected at least one judge-scored claim in the demo seed's completed run").toBeTruthy();

  // A fresh navigation, so no dialog, dropdown or toast left open by an earlier test
  // (or by asOwner's own org switcher) can leave a base-ui portal
  // (data-base-ui-inert) intercepting clicks on this page.
  await page.goto("about:blank");
  await page.goto(`/runs/${completed!.id}`);
  await expect(page.getByText(/^Completed$/i).first()).toBeVisible();
  await expect(page.locator("[data-base-ui-portal]")).toHaveCount(0);

  // Click the citation's own expand toggle by its accessible name (the button itself,
  // not a parent traversal from its text node, which is one DOM level more fragile),
  // and confirm it actually reports expanded before looking for the reveal button
  // inside it. The first citation row starts expanded by default
  // (CollapsibleCitation's defaultOpen={i === 0} in claim-card.tsx), so if the
  // judge-scored citation happens to be that first row, clicking it unconditionally
  // would toggle it closed instead of open.
  const citationToggle = page.getByRole("button", { name: judgedCitation!.raw_text, exact: true });
  const alreadyExpanded = (await citationToggle.getAttribute("aria-expanded")) === "true";
  if (!alreadyExpanded) await citationToggle.click();
  await expect(citationToggle).toHaveAttribute("aria-expanded", "true");
  const revealButton = page.getByRole("button", { name: /view judge reveal/i });
  await expect(revealButton.first()).toBeVisible();
  await revealButton.first().click();
  await expect(page.getByRole("heading", { name: "Judge reveal" })).toBeVisible();
  // exact: true, since the dialog's own description text ("The raw request and
  // response for this claim's judge call...") also contains the bare word "Request".
  await expect(page.getByText("Request", { exact: true })).toBeVisible();
  await expect(page.getByText("Response", { exact: true })).toBeVisible();
});

test("compare two runs: select two from the list and see the changed/unchanged breakdown", async ({ page }) => {
  await asOwner(page, "/runs");
  await expect(page.getByRole("heading", { name: "Verification runs" })).toBeVisible();

  // The table renders only after its own query resolves, so a fresh navigation can
  // briefly show zero rows; wait for at least one before counting (the same race
  // already hit in 02-documents-and-verification.spec.ts's re-verify test).
  const rows = page.locator("table tbody tr");
  await expect(rows.first()).toBeVisible();
  const rowCount = await rows.count();
  expect(rowCount, "expected at least two completed runs (demo seed plus the e2e re-verification)").toBeGreaterThanOrEqual(2);

  await rows.nth(0).getByRole("checkbox").check();
  await rows.nth(1).getByRole("checkbox").check();
  await page.getByRole("link", { name: /compare selected/i }).click();

  await expect(page.getByRole("heading", { name: "Compare verification runs" })).toBeVisible();
  await expect(page.getByText("Earlier run", { exact: true })).toBeVisible();
  await expect(page.getByText("Later run", { exact: true })).toBeVisible();
  await expect(page.getByText(/changed verdicts/i)).toBeVisible();
});
