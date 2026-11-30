# ADR-0003: Editing a document creates a new version; a verification run is immutable once created

- **Status:** Accepted
- **Date:** 2026-11-12

## Context

A document under review changes: an author fixes a broken link, adds a missing citation,
or edits the surrounding claim after seeing a previous verdict. If re-verifying simply
overwrote the previous run's rows, two problems follow. First, a user cannot see what
actually changed between the before and after. Second, an audit trail that can be silently
rewritten is not an audit trail: PLAN.md's AC9 requires that a past run's results are never
silently overwritten.

## Decision

`documents` and `document_versions` are separate tables. Uploading a document creates a
`Document`; every subsequent upload against the same document creates a new
`DocumentVersion` row with an incrementing `version_number`, never mutating the previous
version's `raw_text`. A `VerificationRun` always pins exactly one `document_version_id` and,
once created, its own rows (`citations`, `claims`, `evidence`, `judge_calls`) are
insert-only for that run: a re-verification is a brand new `VerificationRun` row against
the new version, never an update to the old run's rows. The dashboard's comparison screen
reads two completed run ids and diffs their claim statuses; it performs no write.

## Consequences

**Good**
- A user can always see the document's full history and compare any two runs, including
  across edits, since neither run's rows are ever touched after it completes.
- The audit log's claim that "a verification result was recorded" stays true forever; no
  later action can make that row disappear or change retroactively.

**Bad / caveats**
- Storage grows with every re-verification; there is no 0.1.0 retention policy to prune old
  runs or versions. Acceptable at this scope; a retention policy is a reasonable later
  addition if a deployment accumulates enough history to matter.

## Alternatives considered

- **Overwrite the previous run in place.** Rejected: directly violates AC9 and destroys the
  audit trail the whole product exists to provide.
- **Store only a diff between versions instead of the full text.** Rejected: unnecessary
  complexity for 0.1.0's document sizes (plain text and Markdown), and it would complicate
  pinning a run to an exact, independently readable version.
