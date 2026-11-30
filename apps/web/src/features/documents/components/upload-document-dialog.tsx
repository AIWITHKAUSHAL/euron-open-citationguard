"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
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
import { Input, Textarea } from "@/components/ui/input";
import { errorMessage } from "@/lib/api/errors";

import { useUploadDocument } from "../api";

const MAX_BYTES = 2_000_000;

export function UploadDocumentDialog({
  orgId,
  open,
  onOpenChange,
}: {
  orgId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const router = useRouter();
  const upload = useUploadDocument(orgId);
  const [name, setName] = React.useState("");
  const [rawText, setRawText] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  function handleOpenChange(nextOpen: boolean) {
    if (!nextOpen) {
      setName("");
      setRawText("");
      setError(null);
    }
    onOpenChange(nextOpen);
  }

  async function handleFile(file: File) {
    if (!/\.(txt|md|markdown)$/i.test(file.name)) {
      setError("Only plain text and Markdown files are supported in 0.1.0. PDF and DOCX are roadmap.");
      return;
    }
    const text = await file.text();
    setRawText(text);
    if (!name.trim()) setName(file.name.replace(/\.[^.]+$/, ""));
    setError(null);
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) {
      setError("Give the document a name.");
      return;
    }
    if (!rawText.trim()) {
      setError("Paste the document's text, or choose a .txt / .md file.");
      return;
    }
    if (new TextEncoder().encode(rawText).length > MAX_BYTES) {
      setError("This document is too large (2 MB limit in 0.1.0).");
      return;
    }
    setError(null);
    upload.mutate(
      { name: name.trim(), raw_text: rawText },
      {
        onSuccess: (document) => {
          toast.success(`Uploaded ${document.name}.`);
          handleOpenChange(false);
          router.push(`/documents/${document.id}`);
        },
        onError: (err) => setError(errorMessage(err)),
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Upload a document</DialogTitle>
          <DialogDescription>
            Plain text or Markdown in 0.1.0. Every DOI, URL and numbered reference line is extracted and
            checked once you queue a verification run.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="flex min-h-0 flex-col">
          <DialogBody className="space-y-4">
            <Field label="Name" htmlFor="doc-name">
              <Input
                id="doc-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="A Survey of Automated Citation Verification"
              />
            </Field>
            <Field
              label="Text"
              htmlFor="doc-text"
              error={error ?? undefined}
              hint="Paste the document's text, or choose a file below."
            >
              <Textarea
                id="doc-text"
                rows={8}
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="Paste the document's full text here..."
                className="font-mono text-[12.5px]"
              />
            </Field>
            <div>
              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,.md,.markdown"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void handleFile(file);
                  e.target.value = "";
                }}
              />
              <Button type="button" variant="outline" size="sm" onClick={() => fileInputRef.current?.click()}>
                Choose a .txt or .md file instead
              </Button>
            </div>
          </DialogBody>
          <DialogFooter>
            <Button type="button" variant="ghost" onClick={() => handleOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={upload.isPending}>
              {upload.isPending ? "Uploading..." : "Upload document"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
