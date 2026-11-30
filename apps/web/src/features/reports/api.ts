"use client";

import { useQuery } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api/client";
import { qk, STALE } from "@/lib/query-keys";
import { isRunInProgress } from "@/lib/status";

/** The run's full verification report: every claim with its status, its citation and
 * its evidence, plus an opt-in composite score always shown with the breakdown (see
 * docs/PLAN.md's AC8: a composite score is never the only thing shown). The run detail
 * screen (features/runs/components/run-detail-screen.tsx) reads this, not useRunDetail,
 * so this query needs its own poll while the run is queued or running, the same pattern
 * useRuns and useRunDetail already use: without it, a run opened right after queuing
 * fetches its report exactly once and never notices the run finish. */
export function useReport(orgId: string, runId: string | undefined) {
  return useQuery({
    queryKey: qk.report(orgId, runId ?? ""),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/orgs/{org_id}/runs/{run_id}/report", {
          params: { path: { org_id: orgId, run_id: runId ?? "" } },
        }),
      ),
    enabled: !!orgId && !!runId,
    staleTime: STALE.list,
    refetchInterval: (query) =>
      query.state.data && isRunInProgress(query.state.data.run.status) ? STALE.runInProgress : false,
  });
}

/** The CSV export is a plain authenticated GET: same-origin cookie travels automatically,
 * no fetch/blob needed, so a direct navigation (or an anchor's href) downloads it. */
export function reportCsvUrl(orgId: string, runId: string): string {
  return `/api/v1/orgs/${orgId}/runs/${runId}/report.csv`;
}

export function reportJsonUrl(orgId: string, runId: string): string {
  return `/api/v1/orgs/${orgId}/runs/${runId}/report`;
}
