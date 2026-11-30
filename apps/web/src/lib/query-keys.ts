/**
 * Query keys in one place, so invalidation after a mutation names exactly what it
 * touched. Every list is scoped under the signed-in organization's id.
 */
export const qk = {
  me: ["auth", "me"] as const,
  orgs: ["orgs"] as const,
  members: (orgId: string) => ["orgs", orgId, "members"] as const,
  apiKeys: (orgId: string) => ["orgs", orgId, "api-keys"] as const,
  documents: (orgId: string) => ["orgs", orgId, "documents"] as const,
  document: (orgId: string, documentId: string) => ["orgs", orgId, "documents", "detail", documentId] as const,
  documentVersions: (orgId: string, documentId: string) =>
    ["orgs", orgId, "documents", "detail", documentId, "versions"] as const,
  runs: (orgId: string) => ["orgs", orgId, "runs"] as const,
  runsForDocument: (orgId: string, documentId: string) => ["orgs", orgId, "runs", { documentId }] as const,
  run: (orgId: string, runId: string) => ["orgs", orgId, "runs", "detail", runId] as const,
  report: (orgId: string, runId: string) => ["orgs", orgId, "runs", "detail", runId, "report"] as const,
  auditLog: (orgId: string) => ["orgs", orgId, "audit-log"] as const,
};

/** staleTime per kind of data, chosen deliberately. A running verification run polls much faster. */
export const STALE = {
  config: 30_000,
  list: 10_000,
  runInProgress: 2_000,
} as const;
