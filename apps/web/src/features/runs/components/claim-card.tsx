"use client";

import { ChevronDownIcon, FileSearchIcon, GavelIcon } from "lucide-react";
import * as React from "react";

import {
  Dialog,
  DialogBody,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Chip } from "@/components/ui/chip";
import type { Citation, Claim } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";
import { claimStatusLabel, claimStatusTone, isDeterministicOnly } from "@/lib/status";

/** One claim attributed to a citation: its text, its verdict, the evidence behind it,
 * and (when a judge was actually called) a reveal of the raw judge exchange. A
 * deterministic-only verdict never shows a judge reveal, since none was called (see
 * docs/PLAN.md's AC7). */
export function ClaimCard({ claim, citation }: { claim: Claim; citation: Citation }) {
  const [judgeOpen, setJudgeOpen] = React.useState(false);
  const deterministicOnly = isDeterministicOnly(claim.status, citation.status);
  const evidence = claim.evidence ?? [];

  return (
    <div className="rounded-xl bg-muted/50 p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="min-w-0 flex-1 text-[13px] leading-relaxed text-foreground">{claim.claim_text}</p>
        <Chip tone={claimStatusTone(claim.status)} className="shrink-0">
          {claimStatusLabel(claim.status)}
        </Chip>
      </div>

      {evidence.length > 0 && (
        <div className="mt-3 space-y-2">
          {evidence.map((e) => (
            <div key={e.id} className="flex gap-2 rounded-lg bg-card p-3 text-xs">
              <FileSearchIcon className="mt-0.5 size-3.5 shrink-0 text-muted-foreground" />
              <div className="min-w-0">
                <div className="mb-1 font-medium text-muted-foreground">Evidence passage</div>
                <p className="leading-relaxed text-foreground">{e.passage}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="mt-3 flex items-center gap-3 text-[11.5px] text-muted-foreground">
        {deterministicOnly ? (
          <span>Settled deterministically. No model call was made.</span>
        ) : claim.judge_call ? (
          <button
            type="button"
            onClick={() => setJudgeOpen(true)}
            className="flex items-center gap-1.5 font-medium text-primary hover:underline"
          >
            <GavelIcon className="size-3.5" />
            View judge reveal
          </button>
        ) : (
          <span>No evidence was available to judge.</span>
        )}
      </div>

      {claim.judge_call && (
        <Dialog open={judgeOpen} onOpenChange={setJudgeOpen}>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle>Judge reveal</DialogTitle>
              <DialogDescription>
                The raw request and response for this claim&apos;s judge call, auditable from the same screen
                the verdict is shown on.
              </DialogDescription>
            </DialogHeader>
            <DialogBody className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <Chip tone="primary">{claim.judge_call.provider}</Chip>
                <Chip tone="neutral">{claim.judge_call.model}</Chip>
                <Chip tone="neutral">rubric {claim.judge_call.rubric_version}</Chip>
                {claim.judge_call.is_same_family_as_document && (
                  <Chip tone="warning">Same provider family as the document</Chip>
                )}
              </div>
              <div className="text-[11.5px] text-muted-foreground">
                Called {formatDateTime(claim.judge_call.called_at)}
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold text-muted-foreground">Request</div>
                <pre className="max-h-40 overflow-auto rounded-lg bg-muted p-3 text-[11.5px] leading-relaxed whitespace-pre-wrap">
                  {JSON.stringify(claim.judge_call.raw_request, null, 2)}
                </pre>
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold text-muted-foreground">Response</div>
                <pre className="max-h-40 overflow-auto rounded-lg bg-muted p-3 text-[11.5px] leading-relaxed whitespace-pre-wrap">
                  {JSON.stringify(claim.judge_call.raw_response, null, 2)}
                </pre>
              </div>
            </DialogBody>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
}

export function CollapsibleCitation({
  citation,
  defaultOpen = false,
  children,
}: {
  citation: Citation;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = React.useState(defaultOpen);
  return (
    <div className="border-b border-hairline last:border-0">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full items-center gap-3 px-5 py-3.5 text-left hover:bg-muted/40"
      >
        <ChevronDownIcon className={cn("size-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-180")} />
        <div className="min-w-0 flex-1">
          <div className="truncate font-mono text-[12.5px] text-foreground">{citation.raw_text}</div>
        </div>
      </button>
      {open && <div className="px-5 pb-4">{children}</div>}
    </div>
  );
}
