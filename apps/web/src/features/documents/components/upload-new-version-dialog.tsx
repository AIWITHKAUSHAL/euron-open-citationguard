"use client";

import * as React from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogBody,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Field } from "@/components/ui/label";
import { Textarea } from "@/components/ui/input";
import { errorMessage } from "@/lib/api/errors";

import { useUploadNewVersion } from "../api";

const MAX_BYTES = 2_000_000;

export function UploadNewVersionDialog({
  orgId,
  documentId,
  open,
  onOpenChange,
}: {
  orgId: string;
  documentId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const upload = useUploadNewVersion(orgId, documentId);
  const [rawText, setRawText] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);

  function handleOpenChange(nextOpen: boolean) {
    if (!nextOpen) {
      setRawText("");
      setError(null);
    }
    onOpenChange(nextOpen);
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!rawText.trim()) {
      setError("Paste the edited text for the new version.");
      return;
    }
    if (new TextEncoder().encode(rawText).length > MAX_BYTES) {
      setError("This document is too large (2 MB limit in 0.1.0).");
      return;
    }
    setError(null);
    upload.mutate(
      { raw_text: rawText },
      {
        onSuccess: (version) => {
          toast.success(`Uploaded version ${version.version_number}.`);
          handleOpenChange(false);
        },
        onError: (err) => setError(errorMessage(err)),
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Upload a new version</DialogTitle>
          <DialogDescription>
            The past version and every run against it stay exactly as they were. Verify the new version to
            see what changed.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="flex min-h-0 flex-col">
          <DialogBody className="space-y-4">
            <Field label="Edited text" htmlFor="new-version-text" error={error ?? undefined}>
              <Textarea
                id="new-version-text"
                rows={10}
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="Paste the document's edited full text here..."
                className="font-mono text-[12.5px]"
              />
            </Field>
          </DialogBody>
          <DialogFooter>
            <Button type="button" variant="ghost" onClick={() => handleOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={upload.isPending}>
              {upload.isPending ? "Uploading..." : "Upload new version"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
