# Walkthrough: uploading a document and reading the result

This follows exactly what `make demo` seeds (`apps/api/src/citationguard/demo/seed.py`)
and what the dashboard actually shows, run through the real worker code path
(`run_verification`), never a staged or fabricated result.

```bash
make up
make demo
```

`make demo` prints three demo accounts (owner, an editor, a viewer) and creates one
organization with one seeded document, "A Survey of Automated Citation Verification."

## The document

The seeded text cites six sources, deliberately covering five of the six claim states in
one pass:

1. **A claim near a DOI that resolves cleanly** (`10.1000/valid-paper`): "the proposed
   method correctly flagged 97 percent of fabricated references." The mock source service
   resolves this DOI with an abstract that genuinely supports the number, so the claim
   lands `verified`.
2. **The same figure near a different DOI** (`10.1000/contradicted-paper`): the citation
   resolves, but its evidence passage states a different outcome, so the claim lands
   `contradicted`, a distinct finding from "unsupported": the source does not merely fail
   to confirm the claim, it actively disagrees with it.
3. **A claim near a DOI with no usable abstract** (`10.1000/no-abstract-paper`): the
   citation resolves but there is nothing in the evidence passage to confirm or deny the
   claim, so it lands `unsupported`.
4. **A claim near a retracted DOI** (`10.1000/retracted-paper`): the citation resolves and
   is flagged `is_retracted`, a specific finding distinct from invalid
   (see [ADR-0005](../architecture/adr/0005-six-state-claim-classification.md)); its claim
   is still classified on its own evidence like any resolved citation.
5. **A claim near a dead URL**: the HTTP liveness check fails, the citation's `status`
   becomes `broken`, and its claim lands `invalid_citation` with zero judge calls.
6. **A claim near a DOI that was never registered** (`10.9999/this-doi-was-never-registered`):
   the mock source service (and the real Crossref API, for a genuinely non-existent DOI)
   returns no match, the citation's `status` becomes `invalid`, and its claim lands
   `invalid_citation`, again with zero judge calls.

## Opening the result

1. Sign in to the dashboard (http://localhost:5910) with the owner credentials
   `make demo` printed.
2. **Overview** shows the organization's verdict distribution across all six states at a
   glance, never collapsed into a single pass/fail number.
3. **Documents** lists the seeded document; opening it shows its one version and the
   completed verification run against it.
4. **Run detail** lists every citation found, each with its resolution status (`valid`,
   `invalid`, `broken`, with `is_retracted` shown separately when it applies). Expanding a
   citation shows its claim, the claim's classification state, the evidence passage that
   was retrieved (when one was), and, for a judge-classified claim, the raw judge call: the
   model, the provider, the rubric version, and the `same_family_warning` flag.
5. **Checker** lets you verify a single DOI or URL ad hoc, with no document upload, useful
   for checking one reference in isolation.
6. **Reports** exports the completed run as JSON or CSV, in the same shape the
   `citationguard-cli report export` command produces.
7. **Audit log** shows the login, the run's creation, and (as an owner or admin) every
   judge-response reveal, each with the acting user and timestamp.

## Trying re-verification

Upload a corrected version of the document (fix the dead URL, or point the fabricated DOI
at a real one) under the same document. This creates a new `DocumentVersion` and, when you
start a new run against it, a new `VerificationRun`. Open **Runs** and use the comparison
view to diff the new run against the original: the citation that used to be `broken` now
resolving, and its claim moving out of `invalid_citation` into whatever state its real
evidence supports, with the original run's rows completely unchanged
(see [ADR-0003](../architecture/adr/0003-versioned-reverification-never-overwrites.md)).

## The same thing from the SDK

```python
from citationguard_sdk import CitationGuard

client = CitationGuard(api_url="http://localhost:5930", api_key="cgk_...", org_id="...")
result = client.verify_doi("10.1000/valid-paper")
print(result.summary())
```

`verify_doi` is the Citation Checker screen's programmatic equivalent: it verifies one
citation ad hoc with no document upload, the same deterministic-first, evidence-before-
judgment pipeline every full document run uses.
