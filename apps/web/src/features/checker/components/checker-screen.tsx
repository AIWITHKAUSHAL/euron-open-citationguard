"use client";

import { SearchCheckIcon } from "lucide-react";
import * as React from "react";

import { ErrorState } from "@/components/error-state";
import { Hint } from "@/components/hint";
import { PageHeader } from "@/components/page-header";
import { Surface, SurfaceHeader } from "@/components/surface";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Input } from "@/components/ui/input";
import { Field } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { ClaimCard } from "@/features/runs/components/claim-card";
import { useActiveOrg } from "@/features/orgs/api";
import { errorMessage } from "@/lib/api/errors";
import { citationStatusLabel, citationStatusTone, isRunInProgress, runStatusLabel, runStatusTone } from "@/lib/status";

import { useCheckCitation, useCheckerRun } from "../api";

function looksLikeCitation(value: string): boolean {
  const trimmed = value.trim();
  if (!trimmed) return false;
  return /^10\.\d{4,9}\//.test(trimmed) || /^https?:\/\//.test(trimmed);
}

export function CheckerScreen() {
  const { org } = useActiveOrg();
  const orgId = org?.id ?? "";
  const [input, setInput] = React.useState("");
  const [validationError, setValidationError] = React.useState<string | null>(null);
  const [runId, setRunId] = React.useState<string | null>(null);
  const check = useCheckCitation(orgId);
  const run = useCheckerRun(orgId, runId ?? undefined);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!looksLikeCitation(input)) {
      setValidationError("Enter a DOI (10.xxxx/...) or a URL starting with http:// or https://.");
      return;
    }
    setValidationError(null);
    check.mutate(input.trim(), {
      onSuccess: (queuedRun) => setRunId(queuedRun.id),
      onError: (err) => setValidationError(errorMessage(err)),
    });
  }

  const citations = run.data?.citations ?? [];
  const citation = citations.find((c) => c.raw_text === input.trim()) ?? citations[0];

  return (
    <>
      <PageHeader
        title="Citation checker"
        description="Verify a single DOI or URL ad hoc, without uploading a full document."
      />

      <Surface className="p-5">
        <form onSubmit={submit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Field
            label="DOI or URL"
            htmlFor="checker-input"
            error={validationError ?? undefined}
            className="flex-1"
            labelExtra={
              <Hint text="There is no separate ad hoc endpoint in the API: this creates a small reusable check document behind the scenes and runs the same real verification pipeline as any document upload." />
            }
          >
            <Input
              id="checker-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="10.1000/valid-paper or https://example.com/paper"
              className="font-mono"
            />
          </Field>
          <Button type="submit" disabled={check.isPending || isRunInProgress(run.data?.status ?? "")}>
            <SearchCheckIcon />
            {check.isPending ? "Queuing..." : "Check"}
          </Button>
        </form>
      </Surface>

      {runId && (
        <Surface className="mt-4 overflow-hidden">
          <SurfaceHeader
            title="Result"
            action={run.data && <Chip tone={runStatusTone(run.data.status)}>{runStatusLabel(run.data.status)}</Chip>}
          />
          {run.isPending ? (
            <div className="px-5 pb-4">
              <Skeleton className="h-24 w-full" />
            </div>
          ) : run.isError ? (
            <ErrorState compact error={run.error} onRetry={() => void run.refetch()} />
          ) : isRunInProgress(run.data.status) ? (
            <div className="px-5 pb-5 text-[13px] text-muted-foreground">Resolving the citation now...</div>
          ) : !citation ? (
            <div className="px-5 pb-5 text-[13px] text-muted-foreground">No citation was extracted from that input.</div>
          ) : (
            <div className="px-5 pb-4">
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <Chip tone={citationStatusTone(citation.status)}>{citationStatusLabel(citation.status)}</Chip>
                {citation.resolved_title && (
                  <span className="text-[12.5px] text-muted-foreground">{citation.resolved_title}</span>
                )}
              </div>
              {(citation.claims?.length ?? 0) > 0 && (
                <div className="space-y-3">
                  {(citation.claims ?? []).map((claim) => (
                    <ClaimCard key={claim.id} claim={claim} citation={citation} />
                  ))}
                </div>
              )}
            </div>
          )}
        </Surface>
      )}
    </>
  );
}
