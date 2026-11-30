"use client";

import { FileCheckIcon, PlusIcon, SearchCheckIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface, SurfaceHeader } from "@/components/surface";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useOrgPermissions } from "@/features/orgs/api";
import { useQueueRun, useRunsForDocument } from "@/features/runs/api";
import { errorMessage } from "@/lib/api/errors";
import { formatDateTime } from "@/lib/format";
import { runStatusLabel, runStatusTone } from "@/lib/status";

import { useDocument, useDocumentVersions } from "../api";
import { UploadNewVersionDialog } from "./upload-new-version-dialog";

export function DocumentDetailScreen({ orgId, documentId }: { orgId: string; documentId: string }) {
  const { isMember } = useOrgPermissions();
  const document = useDocument(orgId, documentId);
  const versions = useDocumentVersions(orgId, documentId);
  const runs = useRunsForDocument(orgId, documentId);
  const queueRun = useQueueRun(orgId);
  const router = useRouter();
  const [newVersionOpen, setNewVersionOpen] = React.useState(false);

  function verify() {
    queueRun.mutate(
      { document_id: documentId },
      {
        onSuccess: (run) => {
          toast.success("Verification run queued.");
          router.push(`/runs/${run.id}`);
        },
        onError: (err) => toast.error(errorMessage(err)),
      },
    );
  }

  if (document.isPending) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }
  if (document.isError) {
    return <ErrorState error={document.error} onRetry={() => void document.refetch()} />;
  }

  const doc = document.data;

  return (
    <>
      <PageHeader
        title={doc.name}
        description={`Uploaded ${formatDateTime(doc.created_at)}, currently at version ${doc.latest_version.version_number}.`}
        actions={
          isMember && (
            <>
              <Button variant="outline" onClick={() => setNewVersionOpen(true)}>
                <PlusIcon />
                Upload new version
              </Button>
              <Button onClick={verify} disabled={queueRun.isPending}>
                <SearchCheckIcon />
                {queueRun.isPending ? "Queuing..." : "Verify now"}
              </Button>
            </>
          )
        }
      />

      <div className="flex flex-col gap-4">
        <Surface className="overflow-hidden">
          <SurfaceHeader title="Versions" description="Re-verifying an edited document creates a new version; past runs are never overwritten." />
          {versions.isPending ? (
            <div className="px-5 pb-4">
              <Skeleton className="h-20 w-full" />
            </div>
          ) : versions.isError ? (
            <ErrorState compact error={versions.error} onRetry={() => void versions.refetch()} />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Version</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {versions.data.map((v) => (
                  <TableRow key={v.id}>
                    <TableCell className="font-medium text-foreground">v{v.version_number}</TableCell>
                    <TableCell className="text-muted-foreground">{formatDateTime(v.created_at)}</TableCell>
                    <TableCell>
                      {v.id === doc.latest_version.id && <Chip tone="primary">Latest</Chip>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </Surface>

        <Surface className="overflow-hidden">
          <SurfaceHeader title="Verification runs" description="Every run queued for this document, newest first." />
          {runs.isPending ? (
            <div className="px-5 pb-4">
              <Skeleton className="h-20 w-full" />
            </div>
          ) : runs.isError ? (
            <ErrorState compact error={runs.error} onRetry={() => void runs.refetch()} />
          ) : !runs.data || runs.data.length === 0 ? (
            <EmptyState
              icon={FileCheckIcon}
              compact
              title="No verification runs yet"
              description="Queue a run to extract and check every citation in this document."
              action={
                isMember && (
                  <Button onClick={verify} disabled={queueRun.isPending}>
                    <SearchCheckIcon />
                    Verify now
                  </Button>
                )
              }
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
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
      </div>
      <UploadNewVersionDialog
        orgId={orgId}
        documentId={documentId}
        open={newVersionOpen}
        onOpenChange={setNewVersionOpen}
      />
    </>
  );
}
