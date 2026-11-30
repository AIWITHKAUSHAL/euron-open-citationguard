"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { api, unwrap } from "@/lib/api/client";
import { qk } from "@/lib/query-keys";
import { isRunInProgress } from "@/lib/status";

const CHECKER_DOCUMENT_NAME = "Citation checker (ad hoc)";

/**
 * There is no standalone "verify one DOI or URL" endpoint in the API (only a full
 * document upload plus a verification run). The checker screen reuses those two real
 * endpoints: it finds or creates one small reusable document named below, uploads the
 * raw citation text as a new version, and queues a run against it, the same path a
 * document upload takes. Nothing here is a mock: the run that comes back resolved the
 * citation against the real (or demo) source service exactly like any other run.
 */
export function useCheckCitation(orgId: string) {
  const client = useQueryClient();
  const [documentsData, setDocumentsData] = React.useState<{ id: string } | null>(null);

  async function ensureCheckerDocument(rawText: string): Promise<string> {
    const documents = await unwrap(api.GET("/api/v1/orgs/{org_id}/documents", { params: { path: { org_id: orgId } } }));
    const existing = documents.find((d) => d.name === CHECKER_DOCUMENT_NAME);
    if (existing) {
      await unwrap(
        api.POST("/api/v1/orgs/{org_id}/documents/{document_id}/versions", {
          params: { path: { org_id: orgId, document_id: existing.id } },
          body: { raw_text: rawText },
        }),
      );
      return existing.id;
    }
    const created = await unwrap(
      api.POST("/api/v1/orgs/{org_id}/documents", {
        params: { path: { org_id: orgId } },
        body: { name: CHECKER_DOCUMENT_NAME, raw_text: rawText },
      }),
    );
    return created.id;
  }

  const mutation = useMutation({
    mutationFn: async (rawText: string) => {
      const documentId = await ensureCheckerDocument(rawText);
      setDocumentsData({ id: documentId });
      const run = await unwrap(
        api.POST("/api/v1/orgs/{org_id}/runs", { params: { path: { org_id: orgId } }, body: { document_id: documentId } }),
      );
      return run;
    },
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: qk.documents(orgId) });
      void client.invalidateQueries({ queryKey: qk.runs(orgId) });
    },
  });

  return { ...mutation, documentId: documentsData?.id };
}

export function useCheckerRun(orgId: string, runId: string | undefined) {
  return useQuery({
    queryKey: qk.run(orgId, runId ?? ""),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/orgs/{org_id}/runs/{run_id}", {
          params: { path: { org_id: orgId, run_id: runId ?? "" } },
        }),
      ),
    enabled: !!orgId && !!runId,
    refetchInterval: (query) => (query.state.data && isRunInProgress(query.state.data.status) ? 1500 : false),
  });
}
