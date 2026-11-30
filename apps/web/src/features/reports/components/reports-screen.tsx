"use client";

import { ClipboardListIcon, DownloadIcon } from "lucide-react";
import Link from "next/link";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface } from "@/components/surface";
import { TableSkeleton } from "@/components/table-skeleton";
import { buttonVariants } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useActiveOrg } from "@/features/orgs/api";
import { useRuns } from "@/features/runs/api";
import { formatDateTime } from "@/lib/format";
import { runStatusLabel, runStatusTone } from "@/lib/status";

import { reportCsvUrl, reportJsonUrl } from "../api";

export function ReportsScreen() {
  const { org } = useActiveOrg();
  const orgId = org?.id ?? "";
  const runs = useRuns(orgId);
  const completed = (runs.data ?? []).filter((r) => r.status === "completed");

  return (
    <>
      <PageHeader
        title="Reports"
        description="Export any completed verification run as JSON or CSV. Every export lists every claim with its status, its citation and a link to its evidence."
      />
      <Surface className="overflow-hidden">
        {runs.isPending ? (
          <TableSkeleton rows={5} cols={4} />
        ) : runs.isError ? (
          <ErrorState error={runs.error} onRetry={() => void runs.refetch()} />
        ) : completed.length === 0 ? (
          <EmptyState
            icon={ClipboardListIcon}
            title="No completed runs to export yet"
            description="Once a verification run finishes, its report becomes exportable here."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Run</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Finished</TableHead>
                <TableHead className="w-48" />
              </TableRow>
            </TableHeader>
            <TableBody>
              {completed.map((run) => (
                <TableRow key={run.id}>
                  <TableCell>
                    <Link href={`/runs/${run.id}`} className="font-mono text-[12.5px] text-foreground hover:underline">
                      {run.id.slice(0, 8)}
                    </Link>
                  </TableCell>
                  <TableCell>
                    <Chip tone={runStatusTone(run.status)}>{runStatusLabel(run.status)}</Chip>
                  </TableCell>
                  <TableCell className="text-muted-foreground">{formatDateTime(run.finished_at)}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <a
                        href={reportJsonUrl(orgId, run.id)}
                        target="_blank"
                        rel="noreferrer"
                        className={buttonVariants({ variant: "outline", size: "xs" })}
                      >
                        <DownloadIcon />
                        JSON
                      </a>
                      <a href={reportCsvUrl(orgId, run.id)} className={buttonVariants({ variant: "outline", size: "xs" })}>
                        <DownloadIcon />
                        CSV
                      </a>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Surface>
    </>
  );
}
