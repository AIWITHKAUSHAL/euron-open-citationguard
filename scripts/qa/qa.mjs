/**
 * Browser QA (make qa): signs in through the real form, visits every dashboard page in
 * light and dark at desktop and phone width, saves screenshots, and fails on console
 * errors, failed or 4xx/5xx requests, broken images, empty unexplained states and
 * horizontal overflow.
 *
 *   make qa
 *   QA_BASE=http://localhost:5910 QA_OUT=./output node qa.mjs
 *   QA_PAGES=/,/documents QA_THEMES=dark QA_SIZES=desktop node qa.mjs
 *
 * Uses Puppeteer's bundled Chromium; set CHROME_PATH to use a local browser instead.
 */
import { mkdir } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer";

const BASE = process.env.QA_BASE ?? "http://localhost:5910";
const OUT = process.env.QA_OUT ?? path.resolve("output");
const EMAIL = process.env.QA_EMAIL ?? "owner@citationguard.demo";
const PASSWORD = process.env.QA_PASSWORD ?? process.env.CG_DEMO_PASSWORD ?? "dev-demo-password-not-for-production";
const CHROME = process.env.CHROME_PATH && existsSync(process.env.CHROME_PATH) ? process.env.CHROME_PATH : undefined;
const DEMO_ORG_NAME = "Riverside Research";

// The nine primary dashboard screens from docs/PLAN.md, plus sign in. ":firstDoc" and
// ":firstRun" are resolved once, after sign in, from the demo seed's own real data.
const ALL_PAGES = [
  "/login",
  "/",
  "/documents",
  "/documents/:firstDoc",
  "/checker",
  "/runs",
  "/runs/:firstRun",
  "/runs/compare?a=:firstRun&b=:firstRun",
  "/reports",
  "/audit",
  "/settings",
];
const PAGES = process.env.QA_PAGES ? process.env.QA_PAGES.split(",") : ALL_PAGES;
const THEMES = (process.env.QA_THEMES ?? "light,dark").split(",");
const SIZES = {
  desktop: { width: 1440, height: 900 },
  phone: { width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
};
const SIZE_KEYS = (process.env.QA_SIZES ?? "desktop,phone").split(",");
const FULL = process.env.QA_FULL !== "0";

function slug(p) {
  return p === "/" ? "overview" : p.replace(/^\//, "").replace(/[/:?&=]/g, "-");
}

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });
  const problems = [];
  let firstDoc = null;
  let firstRun = null;

  for (const theme of THEMES) {
    for (const sizeKey of SIZE_KEYS) {
      const ctx = await browser.createBrowserContext();
      const page = await ctx.newPage();
      await page.setViewport(SIZES[sizeKey]);
      await page.evaluateOnNewDocument((t) => {
        try {
          localStorage.setItem("theme", t);
        } catch {}
      }, theme);
      const consoleErrors = [];
      page.on("console", (m) => {
        if (m.type() === "error") consoleErrors.push(m.text());
      });
      page.on("pageerror", (e) => consoleErrors.push(`pageerror: ${e.message}`));
      page.on("requestfailed", (r) => {
        const err = r.failure()?.errorText ?? "";
        if (!err.includes("ERR_ABORTED")) consoleErrors.push(`requestfailed ${r.url()} ${err}`);
      });
      page.on("response", (r) => {
        if (r.status() >= 400) consoleErrors.push(`HTTP ${r.status()} ${r.url()}`);
      });

      // Sign in through the real form once per context.
      await page.goto(`${BASE}/login`, { waitUntil: "networkidle2" });
      if (PAGES.includes("/login")) {
        await new Promise((r) => setTimeout(r, 400));
        await page.screenshot({ path: path.join(OUT, `${sizeKey}-${theme}-login.png`) });
      }
      await page.type("#email", EMAIL);
      await page.type("#password", PASSWORD);
      await page.click("button[type=submit]");
      // The dashboard redirects with router.replace (a client-side navigation), which
      // Puppeteer's waitForNavigation does not reliably observe; wait for a real
      // dashboard element instead of a navigation event, the same signal the e2e
      // suite's own asOwner() helper trusts.
      await page.waitForSelector('button[aria-label="Account menu"]', { timeout: 15_000 });

      // The active organization is a Zustand store in localStorage, separate from the
      // session cookie; a fresh context with no entry falls back to orgs[0], not
      // reliably the demo org once other organizations exist (the e2e suite's own
      // tenant-isolation test creates more under this account). Pin the demo org
      // explicitly so every QA screenshot shows real seeded data, never an empty
      // isolated org by accident.
      const orgs = await page.evaluate(async () => {
        const r = await fetch("/api/v1/orgs");
        return r.ok ? await r.json() : [];
      });
      const demoOrg = orgs.find((o) => o.name === DEMO_ORG_NAME) ?? orgs[0] ?? null;
      if (demoOrg) {
        await page.evaluate((org) => {
          try {
            const raw = localStorage.getItem("citationguard.ui");
            const parsed = raw ? JSON.parse(raw) : { state: {}, version: 1 };
            parsed.state = { ...parsed.state, activeOrgId: org.id };
            localStorage.setItem("citationguard.ui", JSON.stringify(parsed));
          } catch {}
        }, demoOrg);
        await page.reload({ waitUntil: "networkidle2" });
        // The org preference store rehydrates from localStorage asynchronously after
        // mount (skipHydration: true, see lib/store.ts), so "networkidle2" alone can
        // resolve before React has applied it; wait for the sidebar to actually show
        // the pinned org's name before trusting any org-scoped fetch in this context.
        await page
          .waitForFunction(
            (name) => document.body.innerText.includes(name),
            demoOrg.name,
            { timeout: 10_000 },
          )
          .catch(() => {});
      }

      // firstDoc and firstRun are resolved once, from whichever context first
      // confirmed the demo org pinned (not necessarily the first loop iteration, since
      // an early context's pin can still lose the hydration race above).
      if (!firstDoc && demoOrg) {
        firstDoc = await page.evaluate(async (orgId) => {
          const r = await fetch(`/api/v1/orgs/${orgId}/documents`);
          const list = r.ok ? await r.json() : [];
          return list[0]?.id ?? null;
        }, demoOrg.id);
      }
      if (!firstRun && demoOrg) {
        firstRun = await page.evaluate(async (orgId) => {
          const r = await fetch(`/api/v1/orgs/${orgId}/runs`);
          const list = r.ok ? await r.json() : [];
          return list.find((x) => x.status === "completed")?.id ?? list[0]?.id ?? null;
        }, demoOrg.id);
      }

      for (const p of PAGES) {
        if (p === "/login") continue;
        const url = p.replace(/:firstDoc/g, firstDoc ?? "missing").replace(/:firstRun/g, firstRun ?? "missing");
        consoleErrors.length = 0;
        await page.goto(`${BASE}${url}`, { waitUntil: "networkidle2", timeout: 45_000 });
        // AppShell shows a "Loading CitationGuard..." splash until /auth/me and the
        // active org both resolve; under load that can take several seconds, well
        // past a fixed short wait, which was previously leaving the screenshot on the
        // splash instead of the real page. Wait for the splash to be gone (or for an
        // error state, a genuinely different terminal screen) before screenshotting.
        await page
          .waitForFunction(() => !document.body.innerText.includes("Loading CitationGuard"), { timeout: 20_000 })
          .catch(() => {});
        await new Promise((r) => setTimeout(r, 900));
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        const broken = await page.evaluate(() =>
          [...document.images].filter((img) => img.complete && img.naturalWidth === 0).map((img) => img.src),
        );
        // A healthy page with demo data renders no error states (the explicit
        // data-qa='error-state' component) and no empty state that lacks its required
        // heading and description (EmptyState in components/empty-state.tsx always
        // renders an h3 title plus a description paragraph; something that looks empty
        // but skipped that component would be a bare, unexplained dead end).
        const errorStates = await page.evaluate(() =>
          [...document.querySelectorAll("[data-qa='error-state']")].map((el) => el.textContent?.slice(0, 80) ?? ""),
        );
        const bareEmptyLooking = await page.evaluate(() => {
          const main = document.querySelector("main") ?? document.body;
          const text = main.textContent?.trim() ?? "";
          const looksEmpty = /no .* yet|nothing here|no results|not found/i.test(text) && text.length < 400;
          const hasExplainedEmptyState = !!main.querySelector("h3") && /no .* yet/i.test(text);
          return looksEmpty && !hasExplainedEmptyState ? text.slice(0, 120) : null;
        });
        const file = path.join(OUT, `${sizeKey}-${theme}-${slug(p)}.png`);
        await page.screenshot({ path: file, fullPage: FULL });
        const issues = [...consoleErrors];
        if (overflow > 1) issues.push(`horizontal overflow ${overflow}px`);
        for (const src of broken) issues.push(`broken image ${src}`);
        for (const text of errorStates) issues.push(`error state: ${text}`);
        if (bareEmptyLooking) issues.push(`possible unexplained empty state: ${bareEmptyLooking}`);
        if (issues.length) problems.push({ page: p, theme, size: sizeKey, issues });
        console.log(`${issues.length ? "WARN" : "ok  "} ${sizeKey} ${theme} ${p}${issues.length ? `: ${issues.join(" | ")}` : ""}`);
      }
      await ctx.close();
    }
  }
  await browser.close();
  console.log(`\n${problems.length} page(s) with problems. Screenshots in ${OUT}`);
  if (problems.length) process.exitCode = 1;
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
