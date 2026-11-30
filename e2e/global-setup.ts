import { request } from "@playwright/test";

import { OWNER } from "./helpers";

/**
 * Sign in once and share the session cookie with every suite, through the real
 * POST /api/v1/auth/login endpoint the dashboard's own login form calls.
 */
export default async function globalSetup(): Promise<void> {
  const baseURL = process.env.WEB_URL || "http://localhost:5910";
  const ctx = await request.newContext({ baseURL });
  const resp = await ctx.post("/api/v1/auth/login", { data: OWNER });
  if (!resp.ok()) throw new Error(`demo sign-in failed (${resp.status()}): run make demo first`);
  await ctx.storageState({ path: ".auth/owner.json" });
  await ctx.dispose();
}
