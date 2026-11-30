"use client";

import { DownloadIcon, FileCheckIcon } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface, SurfaceHeader } from "@/components/surface";
import { buttonVariants } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Skeleton } from "@/components/ui/skeleton";
import { reportCsvUrl, reportJsonUrl, useReport } from "@/features/reports/api";
import { formatDateTime } from "@/lib/format";
import {
  citationStatusLabel,
  citationStatusTone,
  claimStatusLabel,
  claimStatusTone,
  CLAIM_STATUSES,
  isRunInProgress,
  runStatusLabel,
  runStatusTone,
} from "@/lib/status";

import { ClaimCard, CollapsibleCitation } from "./claim-card";

export function RunDetailScreen({ orgId, runId }: { orgId: string; runId: string }) {
  const report = useReport(orgId, runId);

  if (report.isPending) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }
  if (report.isError) {
    return <ErrorState error={report.error} onRetry={() => void report.refetch()} />;
  }

  const { run, composite_score: compositeScore } = report.data;
  const citations = run.citations ?? [];
  const allClaims = citations.flatMap((c) => c.claims ?? []);
  const statusCounts = CLAIM_STATUSES.map((status) => ({
    status,
    count: allClaims.filter((c) => c.status === status).length,
  })).filter((s) => s.count > 0);

  return (
    <>
      <PageHeader
        title="Verification run"
        description={`Queued ${formatDateTime(run.created_at)}. ${citations.length} citation${citations.length === 1 ? "" : "s"} found, ${allClaims.length} claim${allClaims.length === 1 ? "" : "s"} checked.`}
        actions={
          run.status === "completed" && (
            <>
              <a href={reportJsonUrl(orgId, runId)} target="_blank" rel="noreferrer" className={buttonVariants({ variant: "outline", size: "sm" })}>
                <DownloadIcon />
                JSON
              </a>
              <a href={reportCsvUrl(orgId, runId)} className={buttonVariants({ variant: "outline", size: "sm" })}>
                <DownloadIcon />
                CSV
              </a>
            </>
          )
        }
      />

      <div className="flex flex-col gap-4">
        <Surface className="p-5">
          <div className="flex flex-wrap items-center gap-4">
            <Chip tone={runStatusTone(run.status)}>{runStatusLabel(run.status)}</Chip>
            {isRunInProgress(run.status) && (
              <span className="text-[13px] text-muted-foreground">Checking citations and claims now. This updates automatically.</span>
            )}
            {typeof compositeScore === "number" && (
              <span className="text-[13px] text-muted-foreground">
                Composite score (opt-in, always shown with the breakdown below):{" "}
                <span className="font-semibold text-foreground tabular">{Math.round(compositeScore * 100)}%</span>
              </span>
            )}
          </div>
          {statusCounts.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {statusCounts.map((s) => (
                <Chip key={s.status} tone={claimStatusTone(s.status)}>
                  {claimStatusLabel(s.status)}: {s.count}
                </Chip>
              ))}
            </div>
          )}
        </Surface>

        <Surface className="overflow-hidden">
          <SurfaceHeader
            title="Citations and claims"
            description="Every citation this run found, each claim attributed to it, and the evidence behind every verdict."
          />
          {citations.length === 0 ? (
            <EmptyState
              icon={FileCheckIcon}
              compact
              title={isRunInProgress(run.status) ? "Still checking" : "No citations found"}
              description={
                isRunInProgress(run.status)
                  ? "Citations will appear here as they are extracted and resolved."
                  : "This document version has no DOI, URL or numbered reference line to check."
              }
            />
          ) : (
            <div>
              {citations.map((citation, i) => (
                <CollapsibleCitation key={citation.id} citation={citation} defaultOpen={i === 0}>
                  <div className="mb-3 flex flex-wrap items-center gap-2">
                    <Chip tone={citationStatusTone(citation.status)}>{citationStatusLabel(citation.status)}</Chip>
                    {citation.resolved_title && (
                      <span className="text-[12.5px] text-muted-foreground">{citation.resolved_title}</span>
                    )}
                  </div>
                  {(() => {
                    const claims = citation.claims ?? [];
                    return claims.length === 0 ? (
                      <p className="text-[13px] text-muted-foreground">No claim was extracted near this citation.</p>
                    ) : (
                      <div className="space-y-3">
                        {claims.map((claim) => (
                          <ClaimCard key={claim.id} claim={claim} citation={citation} />
                        ))}
                      </div>
                    );
                  })()}
                </CollapsibleCitation>
              ))}
            </div>
          )}
        </Surface>
      </div>
    </>
  );
}
