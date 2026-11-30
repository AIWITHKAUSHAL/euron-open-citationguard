"use client";

import { FileCheckIcon, FileTextIcon, SearchCheckIcon, ShieldAlertIcon } from "lucide-react";
import Link from "next/link";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { StatTile } from "@/components/stat-tile";
import { buttonVariants } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { useDocuments } from "@/features/documents/api";
import { useActiveOrg } from "@/features/orgs/api";
import { useRuns } from "@/features/runs/api";
import { formatRelative } from "@/lib/format";
import { runStatusLabel, runStatusTone } from "@/lib/status";

import { useClaimsBreakdown } from "../api";
import { ClaimsChart } from "./claims-chart";

export function OverviewScreen() {
  const { org } = useActiveOrg();
  const orgId = org?.id ?? "";
  const documents = useDocuments(orgId);
  const runs = useRuns(orgId);
  const breakdown = useClaimsBreakdown(orgId, runs.data);

  const documentCount = documents.data?.length ?? 0;
  const runCount = runs.data?.length ?? 0;
  const contradictedOrInvalid = (breakdown.counts.contradicted ?? 0) + (breakdown.counts.invalid_citation ?? 0);
  const recentRuns = (runs.data ?? []).slice(0, 8);

  return (
    <>
      <PageHeader
        title="Overview"
        description="Every document you upload, every citation it resolves, every claim it checks, in one place."
        actions={
          <Link href="/documents" className={buttonVariants({ variant: "outline", size: "sm" })}>
            Upload a document
          </Link>
        }
      />
      <div className="flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatTile
            label="Documents"
            value={documents.isPending ? "" : documentCount}
            loading={documents.isPending}
            icon={FileTextIcon}
            caption="Uploaded for verification"
          />
          <StatTile
            label="Verification runs"
            value={runs.isPending ? "" : runCount}
            loading={runs.isPending}
            icon={FileCheckIcon}
            caption="Across every document"
          />
          <StatTile
            label="Contradicted or invalid"
            value={breakdown.isPending ? "" : contradictedOrInvalid}
            loading={breakdown.isPending}
            icon={ShieldAlertIcon}
            accent={contradictedOrInvalid > 0 ? "danger" : "primary"}
            caption={`Sampled from the ${breakdown.sampledRunCount} most recent completed run${breakdown.sampledRunCount === 1 ? "" : "s"}`}
            hint="Computed from the most recently completed runs' own reports, capped to avoid an unbounded number of requests. Not a server-computed organization-wide total."
          />
          <StatTile
            label="Citation checker"
            value={<Link href="/checker" className="hover:underline">Check a citation</Link>}
            icon={SearchCheckIcon}
            caption="Verify a single DOI or URL ad hoc"
          />
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="surface lg:col-span-2 p-5">
            <h2 className="text-[13px] font-semibold text-foreground">Claims by status</h2>
            {breakdown.isError ? (
              <ErrorState title="Could not load the claims breakdown" error={null} compact />
            ) : (
              <ClaimsChart counts={breakdown.counts} />
            )}
          </div>
          <div className="surface p-5">
            <h2 className="mb-3 text-[13px] font-semibold text-foreground">Recent runs</h2>
            {runs.isError ? (
              <ErrorState error={runs.error} onRetry={() => void runs.refetch()} compact />
            ) : recentRuns.length === 0 ? (
              <EmptyState
                icon={FileCheckIcon}
                title="No runs yet"
                description="Upload a document and queue a run to see it here."
                compact
              />
            ) : (
              <ul className="space-y-2.5">
                {recentRuns.map((run) => (
                  <li key={run.id}>
                    <Link
                      href={`/runs/${run.id}`}
                      className="flex items-center justify-between gap-2 rounded-lg px-1.5 py-1 text-[13px] transition-colors hover:bg-accent/60"
                    >
                      <span className="min-w-0 truncate text-foreground">{formatRelative(run.created_at)}</span>
                      <Chip tone={runStatusTone(run.status)}>{runStatusLabel(run.status)}</Chip>
                    </Link>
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
