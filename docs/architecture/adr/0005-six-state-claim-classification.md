# ADR-0005: Six explicit claim states, never a single pass/fail

- **Status:** Accepted
- **Date:** 2026-11-14

## Context

A binary verified/unverified result collapses several genuinely different situations into
one bit: a claim whose source disagrees with it is not the same finding as a claim whose
source simply says nothing on the topic, and neither is the same as a claim whose citation
turned out not to exist at all, or whose source could not be reached during this run.
Collapsing these loses exactly the distinction a reader needs to decide what to do next.

## Decision

Every claim is classified into exactly one of six states, defined in
`citationguard.citations.models.CLAIM_STATUSES` and enforced by the judge's own response
vocabulary (`verifiers/judge.py`'s `_VALID_STATUSES`, which covers five of the six; the
sixth is always decided deterministically):

| State | Meaning |
| --- | --- |
| `verified` | The evidence directly supports the claim. |
| `partially_supported` | The evidence supports part of the claim but not all of it. |
| `unsupported` | The evidence says nothing that confirms or denies the claim. |
| `contradicted` | The evidence states something that disagrees with the claim. |
| `invalid_citation` | The reference itself could not be validated; there is nothing to judge. |
| `inconclusive` | The source could not be reached or accessed during this run. |

`invalid_citation` is always decided deterministically, with zero judge calls, since a
citation that does not resolve has no evidence to retrieve or judge. `inconclusive` is
reserved for a source that exists but could not be reached or usefully assessed this run
(a timeout, an empty abstract); it is a weaker and different claim than "fabricated" and
the two are never merged (PLAN.md's AC5 states this explicitly).

## Consequences

**Good**
- A reader can tell "this is wrong" (`contradicted`) apart from "this was never checked"
  (`unsupported`), "the claim's own citation is fake" (`invalid_citation`), and "we
  could not tell this time" (`inconclusive`), four states a boolean would merge into two
  misleading buckets.
- Each state has its own test (`test_claims.py::test_ac5_*`, one per state), so a future
  change cannot silently collapse two of them back together without a test failing.

**Bad / caveats**
- Six states are more for a dashboard to render clearly than two; the report screen gives
  each state a distinct color and label rather than reusing a generic pass/fail chip.

## Alternatives considered

- **Three states (pass, fail, unknown).** Rejected: still merges `contradicted` with
  `unsupported` (actively wrong versus simply unchecked) and `invalid_citation` with
  `inconclusive` (the citation is fake versus the source was temporarily unreachable),
  losing distinctions the acceptance criteria require.
- **A numeric confidence score instead of discrete states.** Rejected as the only output:
  PLAN.md requires the per-claim breakdown always be visible, and a bare number invites the
  exact "trust a score" behavior this project exists to replace. A composite score remains
  available as an optional, clearly labeled view (AC8), never the only thing shown.
