"use client";

import { FileTextIcon, MoreHorizontalIcon, PlusIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { PageHeader } from "@/components/page-header";
import { Surface } from "@/components/surface";
import { TableSkeleton } from "@/components/table-skeleton";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useActiveOrg, useOrgPermissions } from "@/features/orgs/api";
import { useQueueRun } from "@/features/runs/api";
import { errorMessage } from "@/lib/api/errors";
import { formatDateTime } from "@/lib/format";

import { useDocuments } from "../api";
import { UploadDocumentDialog } from "./upload-document-dialog";

export function DocumentsScreen() {
  const { org } = useActiveOrg();
  const orgId = org?.id ?? "";
  const { isMember } = useOrgPermissions();
  const documents = useDocuments(orgId);
  const queueRun = useQueueRun(orgId);
  const router = useRouter();
  const [uploadOpen, setUploadOpen] = React.useState(false);

  function verify(documentId: string) {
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

  return (
    <>
      <PageHeader
        title="Documents"
        description="Upload a document and CitationGuard extracts every citation, resolves it against its real source, and checks every claim attributed to it."
        actions={
          isMember &&
          documents.data?.length !== 0 && (
            <Button onClick={() => setUploadOpen(true)}>
              <PlusIcon />
              Upload document
            </Button>
          )
        }
      />
      <Surface className="overflow-hidden">
        {documents.isPending ? (
          <TableSkeleton rows={5} cols={4} />
        ) : documents.isError ? (
          <ErrorState error={documents.error} onRetry={() => void documents.refetch()} />
        ) : documents.data.length === 0 ? (
          <EmptyState
            icon={FileTextIcon}
            title="No documents uploaded yet"
            description="Upload a plain text or Markdown document to extract its citations and verify every claim attributed to them."
            action={
              isMember && (
                <Button onClick={() => setUploadOpen(true)}>
                  <PlusIcon />
                  Upload document
                </Button>
              )
            }
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Document</TableHead>
                <TableHead>Latest version</TableHead>
                <TableHead>Uploaded</TableHead>
                <TableHead className="w-10" />
              </TableRow>
            </TableHeader>
            <TableBody>
              {documents.data.map((doc) => (
                <TableRow key={doc.id}>
                  <TableCell>
                    <Link href={`/documents/${doc.id}`} className="font-medium text-foreground hover:underline">
                      {doc.name}
                    </Link>
                  </TableCell>
                  <TableCell className="text-muted-foreground">v{doc.latest_version.version_number}</TableCell>
                  <TableCell className="text-muted-foreground">{formatDateTime(doc.created_at)}</TableCell>
                  <TableCell>
                    <DropdownMenu>
                      <DropdownMenuTrigger
                        aria-label={`Actions for ${doc.name}`}
                        className="flex size-8 items-center justify-center rounded-md text-muted-foreground hover:bg-accent/70 hover:text-foreground"
                      >
                        <MoreHorizontalIcon className="size-4" />
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => router.push(`/documents/${doc.id}`)}>
                          View document
                        </DropdownMenuItem>
                        {isMember && (
                          <DropdownMenuItem onClick={() => verify(doc.id)}>Queue verification run</DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Surface>
      <UploadDocumentDialog orgId={orgId} open={uploadOpen} onOpenChange={setUploadOpen} />
    </>
  );
}
