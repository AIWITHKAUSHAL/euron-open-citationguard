# ADR-0006: Deterministic checks always run before any judge call

- **Status:** Accepted
- **Date:** 2026-11-13

## Context

Classic sentence-pair entailment models (RoBERTa-MNLI style) are documented to degrade on
long real academic passages, which is the documented reason the field moved to LLM-as-judge
for claim-to-evidence checking. But not every question a verification run answers needs a
model at all: whether a DOI resolves, whether a URL returns a successful response, and
whether a Crossref response carries `update-type: retraction` are all facts a deterministic
HTTP call and a field comparison settle completely, with no ambiguity a judge could usefully
add discernment to.

## Decision

The verification pipeline is ordered so every deterministic check runs, and settles what it
can, before any claim is ever handed to a judge:

1. Citation existence (DOI resolution or URL liveness) is decided with zero model calls.
2. Metadata consistency (title, author, year against what the citation text claims) is a
   field comparison, not a model call.
3. Retraction flagging reads Crossref's own `update-type` field directly.
4. Only a claim whose citation resolved, and whose state a deterministic check could not
   already settle, is handed to the judge for the five judge-decidable states
   (`invalid_citation` never reaches the judge at all, see
   [ADR-0005](0005-six-state-claim-classification.md)).

Test suites assert the judge call count at zero for documents with only unresolvable
citations (AC2), proving this ordering is enforced, not just intended.

## Consequences

**Good**
- Lower cost and latency: a document with several fabricated citations completes most of
  its verification with zero model calls.
- Higher trust in the parts of a verdict that do not need to be trusted at all: a DOI
  either resolves or it does not, and that fact is independently reproducible by anyone
  with the same DOI and an HTTP client, unlike a judge's classification of a nuanced claim.
- Determinism-first keeps the judge's job narrow: adjudicate genuinely ambiguous claim-to-
  evidence support, not also re-derive facts a direct lookup already answers more reliably.

**Bad / caveats**
- A citation whose deterministic resolution is itself ambiguous (a DOI that redirects
  through several hops, a URL behind a login wall) still needs a judgment call about what
  "resolved" means; 0.1.0 treats a non-2xx final response as unresolved, which is a
  simplification a later release could refine without touching the ordering principle
  itself.

## Alternatives considered

- **Always classify with the judge, using the deterministic result as one more input.**
  Rejected: wastes a model call on a question already fully answered, and risks a judge
  overriding a deterministic fact (a judge "deciding" a DOI is fine when the HTTP response
  says otherwise) with no benefit.
- **Skip deterministic checks when `MOCK_AI_URL` or `MOCK_SOURCE_URL` is set.** Rejected:
  the whole point of the mock services is that the same code path runs in the demo, in CI
  and in production, so there is exactly one pipeline to trust, not a test-only shortcut.
