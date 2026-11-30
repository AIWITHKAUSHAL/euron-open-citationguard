"use client";

import { ArrowRightIcon, GitCompareIcon } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface, SurfaceHeader } from "@/components/surface";
import { Chip } from "@/components/ui/chip";
import { Skeleton } from "@/components/ui/skeleton";
import { useReport } from "@/features/reports/api";
import { formatDateTime } from "@/lib/format";
import { citationStatusLabel, citationStatusTone, claimStatusLabel, claimStatusTone } from "@/lib/status";

import { matchClaims } from "../match-claims";

export function RunComparisonScreen({ orgId, runIdA, runIdB }: { orgId: string; runIdA: string; runIdB: string }) {
  const reportA = useReport(orgId, runIdA);
  const reportB = useReport(orgId, runIdB);

  if (reportA.isPending || reportB.isPending) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }
  if (reportA.isError) return <ErrorState error={reportA.error} onRetry={() => void reportA.refetch()} />;
  if (reportB.isError) return <ErrorState error={reportB.error} onRetry={() => void reportB.refetch()} />;

  const runA = reportA.data.run;
  const runB = reportB.data.run;
  // Order chronologically so "before" always reads as the earlier run, regardless of
  // which id was passed first.
  const [earlier, later] = runA.created_at <= runB.created_at ? [runA, runB] : [runB, runA];
  const earlierCitations = earlier.citations ?? [];
  const laterCitations = later.citations ?? [];
  const matched = matchClaims(earlier, later);
  const changed = matched.filter((m) => m.before?.status && m.after?.status && m.before.status !== m.after.status);
  const added = matched.filter((m) => !m.before);
  const removed = matched.filter((m) => !m.after);
  const unchanged = matched.filter((m) => m.before?.status && m.after?.status && m.before.status === m.after.status);

  return (
    <>
      <PageHeader
        title="Compare verification runs"
        description="What changed between two runs of the same document: claims that flipped status, were added, or no longer apply."
      />

      <Surface className="mb-4 p-5">
        <div className="flex flex-wrap items-center gap-3 text-[13px]">
          <div>
            <div className="text-muted-foreground">Earlier run</div>
            <div className="font-medium text-foreground">{formatDateTime(earlier.created_at)}</div>
          </div>
          <ArrowRightIcon className="size-4 text-muted-foreground" />
          <div>
            <div className="text-muted-foreground">Later run</div>
            <div className="font-medium text-foreground">{formatDateTime(later.created_at)}</div>
          </div>
        </div>
      </Surface>

      <div className="flex flex-col gap-4">
        <Surface className="overflow-hidden">
          <SurfaceHeader
            title="Changed verdicts"
            description="A claim whose matched text appears in both runs, with a different status."
          />
          {changed.length === 0 ? (
            <EmptyState icon={GitCompareIcon} compact title="No verdicts changed" description="Every matched claim kept the same status across both runs." />
          ) : (
            <ul className="divide-y divide-hairline px-5 pb-4">
              {changed.map((m) => (
                <li key={m.key} className="flex flex-wrap items-center gap-3 py-3">
                  <span className="min-w-0 flex-1 truncate font-mono text-[12.5px] text-muted-foreground">{m.citationText}</span>
                  <Chip tone={claimStatusTone(m.before!.status)}>{claimStatusLabel(m.before!.status)}</Chip>
                  <ArrowRightIcon className="size-3.5 text-muted-foreground" />
                  <Chip tone={claimStatusTone(m.after!.status)}>{claimStatusLabel(m.after!.status)}</Chip>
                </li>
              ))}
            </ul>
          )}
        </Surface>

        {(added.length > 0 || removed.length > 0) && (
          <Surface className="overflow-hidden">
            <SurfaceHeader title="Added or removed" description="Claims that only appear in one of the two runs." />
            <ul className="divide-y divide-hairline px-5 pb-4">
              {added.map((m) => (
                <li key={m.key} className="flex items-center gap-3 py-3">
                  <Chip tone="info">New in later run</Chip>
                  <span className="min-w-0 flex-1 truncate font-mono text-[12.5px] text-muted-foreground">{m.citationText}</span>
                  <Chip tone={claimStatusTone(m.after!.status)}>{claimStatusLabel(m.after!.status)}</Chip>
                </li>
              ))}
              {removed.map((m) => (
                <li key={m.key} className="flex items-center gap-3 py-3">
                  <Chip tone="neutral">Only in earlier run</Chip>
                  <span className="min-w-0 flex-1 truncate font-mono text-[12.5px] text-muted-foreground">{m.citationText}</span>
                  <Chip tone={claimStatusTone(m.before!.status)}>{claimStatusLabel(m.before!.status)}</Chip>
                </li>
              ))}
            </ul>
          </Surface>
        )}

        <Surface className="overflow-hidden">
          <SurfaceHeader title="Unchanged" description={`${unchanged.length} claim${unchanged.length === 1 ? "" : "s"} kept the same verdict.`} />
          {earlierCitations.length === 0 && laterCitations.length === 0 && (
            <EmptyState icon={GitCompareIcon} compact title="Neither run has citations" description="Nothing to compare yet." />
          )}
        </Surface>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="surface p-5">
            <div className="mb-2 text-[13px] font-semibold text-foreground">Earlier run citations</div>
            {earlierCitations.length === 0 ? (
              <p className="text-[13px] text-muted-foreground">No citations.</p>
            ) : (
              <ul className="space-y-1.5">
                {earlierCitations.map((c) => (
                  <li key={c.id} className="flex items-center justify-between gap-2 text-[12.5px]">
                    <span className="min-w-0 truncate font-mono text-muted-foreground">{c.raw_text}</span>
                    <Chip tone={citationStatusTone(c.status)}>{citationStatusLabel(c.status)}</Chip>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="surface p-5">
            <div className="mb-2 text-[13px] font-semibold text-foreground">Later run citations</div>
            {laterCitations.length === 0 ? (
              <p className="text-[13px] text-muted-foreground">No citations.</p>
            ) : (
              <ul className="space-y-1.5">
                {laterCitations.map((c) => (
                  <li key={c.id} className="flex items-center justify-between gap-2 text-[12.5px]">
                    <span className="min-w-0 truncate font-mono text-muted-foreground">{c.raw_text}</span>
                    <Chip tone={citationStatusTone(c.status)}>{citationStatusLabel(c.status)}</Chip>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
