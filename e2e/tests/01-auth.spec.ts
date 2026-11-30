import { expect, test } from "@playwright/test";

import { OWNER, signIn } from "../helpers";

test.describe("sign in", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("signs in through the real form and lands on Overview", async ({ page }) => {
    await signIn(page);
    await expect(page).toHaveURL("/");
    await expect(page.getByRole("button", { name: "Account menu" })).toBeVisible();
  });

  test("a wrong password fails cleanly, in words", async ({ page }) => {
    await page.goto("/login");
    await page.locator("#email").fill(OWNER.email);
    await page.locator("#password").fill("definitely-the-wrong-password");
    await page.getByRole("button", { name: /sign in/i }).click();
    await expect(page.getByText(/incorrect|invalid|could not|failed/i)).toBeVisible();
    await expect(page).toHaveURL(/\/login/);
  });
});

test("dark and light theme toggle persists across a reload", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Account menu" })).toBeVisible();

  const html = page.locator("html");
  const toggle = page.getByRole("button", { name: /switch to (dark|light) theme/i });

  // Force a known starting point regardless of what a previous test left behind.
  if (await page.getByRole("button", { name: /switch to light theme/i }).isVisible()) {
    await page.getByRole("button", { name: /switch to light theme/i }).click();
  }
  await expect(html).not.toHaveClass(/dark/);

  await toggle.click();
  await expect(html).toHaveClass(/dark/);
  await page.reload();
  await expect(page.getByRole("button", { name: "Account menu" })).toBeVisible();
  await expect(html).toHaveClass(/dark/);

  // Leave it back in light mode so screenshots and later specs start predictable.
  await page.getByRole("button", { name: /switch to light theme/i }).click();
  await expect(html).not.toHaveClass(/dark/);
});

test("responsive at phone width: Overview renders with no horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});
