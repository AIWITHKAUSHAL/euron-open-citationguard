"use client";

import { FileCheckIcon, GitCompareIcon } from "lucide-react";
import Link from "next/link";
import * as React from "react";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface } from "@/components/surface";
import { Button, buttonVariants } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Chip } from "@/components/ui/chip";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { TableSkeleton } from "@/components/table-skeleton";
import { useActiveOrg } from "@/features/orgs/api";
import { formatDateTime } from "@/lib/format";
import { runStatusLabel, runStatusTone } from "@/lib/status";

import { useRuns } from "../api";

export function RunsScreen() {
  const { org } = useActiveOrg();
  const orgId = org?.id ?? "";
  const runs = useRuns(orgId);
  const [selected, setSelected] = React.useState<string[]>([]);

  function toggle(runId: string) {
    setSelected((prev) => {
      if (prev.includes(runId)) return prev.filter((id) => id !== runId);
      if (prev.length >= 2) return [prev[1] ?? "", runId].filter(Boolean);
      return [...prev, runId];
    });
  }

  const compareHref = selected.length === 2 ? `/runs/compare?a=${selected[0]}&b=${selected[1]}` : null;

  return (
    <>
      <PageHeader
        title="Verification runs"
        description="Every run queued across every document, newest first. Select two to compare."
        actions={
          compareHref ? (
            <Link href={compareHref} className={buttonVariants({ size: "sm" })}>
              <GitCompareIcon />
              Compare selected
            </Link>
          ) : (
            <Button size="sm" variant="outline" disabled>
              <GitCompareIcon />
              Select two runs to compare
            </Button>
          )
        }
      />
      <Surface className="overflow-hidden">
        {runs.isPending ? (
          <TableSkeleton rows={6} cols={5} />
        ) : runs.isError ? (
          <ErrorState error={runs.error} onRetry={() => void runs.refetch()} />
        ) : runs.data.length === 0 ? (
          <EmptyState
            icon={FileCheckIcon}
            title="No verification runs yet"
            description="Upload a document and queue a run to see its citations, claims and evidence here."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-10" />
                <TableHead>Status</TableHead>
                <TableHead>Started</TableHead>
                <TableHead>Finished</TableHead>
                <TableHead className="w-10" />
              </TableRow>
            </TableHeader>
            <TableBody>
              {runs.data.map((run) => (
                <TableRow key={run.id}>
                  <TableCell>
                    <Checkbox
                      aria-label={`Select run ${run.id} for comparison`}
                      checked={selected.includes(run.id)}
                      onCheckedChange={() => toggle(run.id)}
                    />
                  </TableCell>
                  <TableCell>
                    <Chip tone={runStatusTone(run.status)}>{runStatusLabel(run.status)}</Chip>
                  </TableCell>
                  <TableCell className="text-muted-foreground">{formatDateTime(run.started_at)}</TableCell>
                  <TableCell className="text-muted-foreground">{formatDateTime(run.finished_at)}</TableCell>
                  <TableCell>
                    <Link href={`/runs/${run.id}`} className="text-[13px] font-medium text-primary hover:underline">
                      View
                    </Link>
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
