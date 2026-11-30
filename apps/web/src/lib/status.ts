/**
 * The API exports status fields as plain `string` in its OpenAPI schema (the server
 * validates them against a fixed set itself: see apps/api/src/citationguard/citations
 * CitationStatus and claims/runs' own status constants), so these are known value sets
 * for display purposes, not types narrowed from the generated schema. A value outside
 * the known set still renders, through each function's own fallback, rather than
 * throwing.
 */

export type CitationStatus = "valid" | "broken" | "invalid" | "retracted";

const CITATION_STATUS_LABEL: Record<CitationStatus, string> = {
  valid: "Valid",
  broken: "Broken",
  invalid: "Invalid",
  retracted: "Retracted",
};

export function citationStatusLabel(status: string): string {
  return CITATION_STATUS_LABEL[status as CitationStatus] ?? status;
}

/** Retracted reads as its own distinct tone, never folded into "invalid": the source is
 * real, was real when cited, and has since been withdrawn (see docs/PLAN.md's AC4). */
export function citationStatusTone(status: string): "savings" | "warning" | "danger" | "neutral" {
  if (status === "valid") return "savings";
  if (status === "broken") return "warning";
  if (status === "invalid") return "danger";
  if (status === "retracted") return "danger";
  return "neutral";
}

export type ClaimStatus =
  | "verified"
  | "partially_supported"
  | "unsupported"
  | "contradicted"
  | "invalid_citation"
  | "inconclusive";

export const CLAIM_STATUSES: ClaimStatus[] = [
  "verified",
  "partially_supported",
  "unsupported",
  "contradicted",
  "invalid_citation",
  "inconclusive",
];

const CLAIM_STATUS_LABEL: Record<ClaimStatus, string> = {
  verified: "Verified",
  partially_supported: "Partially supported",
  unsupported: "Unsupported",
  contradicted: "Contradicted",
  invalid_citation: "Invalid citation",
  inconclusive: "Inconclusive",
};

export function claimStatusLabel(status: string): string {
  return CLAIM_STATUS_LABEL[status as ClaimStatus] ?? status;
}

/**
 * Six states, six distinct meanings, never merged: a reader should never have to guess
 * whether "inconclusive" means "fabricated" (it never does: it means the source could
 * not be reached, a weaker and different claim than "contradicted" or
 * "invalid_citation"). See docs/PLAN.md's Verification methodology.
 */
export function claimStatusTone(status: string): "savings" | "warning" | "danger" | "info" | "neutral" {
  if (status === "verified") return "savings";
  if (status === "partially_supported") return "warning";
  if (status === "unsupported") return "warning";
  if (status === "contradicted") return "danger";
  if (status === "invalid_citation") return "danger";
  if (status === "inconclusive") return "info";
  return "neutral";
}

export type RunStatus = "queued" | "running" | "completed" | "failed";

const RUN_STATUS_LABEL: Record<RunStatus, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
};

export function runStatusLabel(status: string): string {
  return RUN_STATUS_LABEL[status as RunStatus] ?? status;
}

export function runStatusTone(status: string): "neutral" | "info" | "savings" | "danger" {
  if (status === "queued") return "neutral";
  if (status === "running") return "info";
  if (status === "completed") return "savings";
  if (status === "failed") return "danger";
  return "neutral";
}

export function isRunInProgress(status: string): boolean {
  return status === "queued" || status === "running";
}

/** A claim status that never needed a judge call: settled by the citation's own
 * deterministic resolution (see docs/PLAN.md's AC2: a fabricated citation's claims are
 * always invalid_citation, with zero model calls). */
export function isDeterministicOnly(claimStatus: string, citationStatus: string): boolean {
  return claimStatus === "invalid_citation" && citationStatus !== "valid";
}
