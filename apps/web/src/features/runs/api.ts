"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { api, unwrap } from "@/lib/api/client";
import type { VerificationRunCreate } from "@/lib/api/types";
import { qk, STALE } from "@/lib/query-keys";
import { isRunInProgress } from "@/lib/status";

import { useDocumentVersions } from "../documents/api";

export function useRuns(orgId: string) {
  return useQuery({
    queryKey: qk.runs(orgId),
    queryFn: () => unwrap(api.GET("/api/v1/orgs/{org_id}/runs", { params: { path: { org_id: orgId } } })),
    enabled: !!orgId,
    staleTime: STALE.list,
    // The API has no SSE or push for run progress yet (see docs/PLAN.md's "Live scan
    // progress"-equivalent roadmap item), so a short poll is how this list actually
    // stays current while anything it shows is still queued or running.
    refetchInterval: (query) => {
      const runs = query.state.data;
      return runs?.some((r) => isRunInProgress(r.status)) ? STALE.runInProgress : false;
    },
  });
}

/**
 * Every run queued for one document (across every version), newest first. The API has
 * no "runs for this document" endpoint (only GET /runs for the whole organization and
 * GET /runs/{run_id}), so this joins client-side: the document's own version ids
 * (GET /documents/{id}/versions) filter the organization's run list by
 * document_version_id. Both calls are real API responses; nothing here is invented.
 */
export function useRunsForDocument(orgId: string, documentId: string | undefined) {
  const runs = useRuns(orgId);
  const versions = useDocumentVersions(orgId, documentId);
  const versionIds = React.useMemo(() => new Set(versions.data?.map((v) => v.id) ?? []), [versions.data]);
  const data = React.useMemo(() => {
    if (!documentId || !runs.data) return undefined;
    return runs.data.filter((r) => versionIds.has(r.document_version_id));
  }, [runs.data, versionIds, documentId]);
  return {
    ...runs,
    isPending: runs.isPending || versions.isPending,
    isError: runs.isError || versions.isError,
    error: runs.error ?? versions.error,
    data,
  };
}

/** One run, polled while it is queued or running so its detail page shows real progress. */
export function useRun(orgId: string, runId: string | undefined) {
  return useQuery({
    queryKey: qk.run(orgId, runId ?? ""),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/orgs/{org_id}/runs/{run_id}", {
          params: { path: { org_id: orgId, run_id: runId ?? "" } },
        }),
      ),
    enabled: !!orgId && !!runId,
    refetchInterval: (query) => (query.state.data && isRunInProgress(query.state.data.status) ? STALE.runInProgress : false),
  });
}

export function useQueueRun(orgId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: VerificationRunCreate) =>
      unwrap(api.POST("/api/v1/orgs/{org_id}/runs", { params: { path: { org_id: orgId } }, body })),
    onSuccess: () => client.invalidateQueries({ queryKey: qk.runs(orgId) }),
  });
}
