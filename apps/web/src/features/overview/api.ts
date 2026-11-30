"use client";

import { useQueries } from "@tanstack/react-query";
import * as React from "react";

import { api, unwrap } from "@/lib/api/client";
import type { VerificationRun } from "@/lib/api/types";
import { STALE } from "@/lib/query-keys";

const RECENT_RUNS_FOR_BREAKDOWN = 10;

/**
 * There is no org-level stats/aggregation endpoint in the API (only per-resource list
 * endpoints), so the Overview screen's claims-by-status breakdown is computed here from
 * real data: the report (real citations and claims) of the most recently completed runs,
 * capped at RECENT_RUNS_FOR_BREAKDOWN to avoid an unbounded fan-out of requests. This is
 * a real aggregate of real server responses, not an invented number; it is a visible
 * recency-limited sample for an organization with many runs, not the organization's
 * entire history. A backend `/orgs/{org_id}/stats` endpoint would make this exact and is
 * worth adding in a later release.
 */
export function useClaimsBreakdown(orgId: string, runs: VerificationRun[] | undefined) {
  const completedRunIds = React.useMemo(
    () =>
      (runs ?? [])
        .filter((r) => r.status === "completed")
        .slice(0, RECENT_RUNS_FOR_BREAKDOWN)
        .map((r) => r.id),
    [runs],
  );

  const queries = useQueries({
    queries: completedRunIds.map((runId) => ({
      queryKey: ["orgs", orgId, "runs", "detail", runId, "report"] as const,
      queryFn: () =>
        unwrap(
          api.GET("/api/v1/orgs/{org_id}/runs/{run_id}/report", {
            params: { path: { org_id: orgId, run_id: runId } },
          }),
        ),
      enabled: !!orgId,
      staleTime: STALE.list,
    })),
  });

  const isPending = queries.some((q) => q.isPending);
  const isError = queries.some((q) => q.isError);
  const counts: Record<string, number> = {};
  let totalClaims = 0;
  for (const q of queries) {
    if (!q.data) continue;
    for (const citation of q.data.run.citations ?? []) {
      for (const claim of citation.claims ?? []) {
        counts[claim.status] = (counts[claim.status] ?? 0) + 1;
        totalClaims += 1;
      }
    }
  }

  return { isPending, isError, counts, totalClaims, sampledRunCount: completedRunIds.length };
}
