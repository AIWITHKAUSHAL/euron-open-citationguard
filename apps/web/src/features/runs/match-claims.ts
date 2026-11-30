export interface MatchedClaim {
  key: string;
  citationText: string;
  before?: { status: string };
  after?: { status: string };
}

interface ReportLike {
  citations?: { raw_text: string; claims?: { claim_text: string; status: string }[] }[];
}

/**
 * Match claims between two runs of the same document by (citation text, claim text),
 * so the comparison screen can tell a changed verdict from a claim that only exists in
 * one of the two runs (see docs/PLAN.md's AC9: a comparison view between two runs of the
 * same document). Matching by raw text rather than by database id is deliberate: a new
 * run creates entirely new Citation and Claim rows (see runs/service.py's
 * run_verification), so ids never carry across runs even when the underlying text is
 * identical.
 *
 * This means a changed verdict is only ever detected when both the citation's raw text
 * and the claim's extracted sentence are byte-identical across the two runs: editing the
 * citation itself (a different DOI or URL) is correctly reported as the old citation
 * removed and a new one added, never as "the same claim, changed," since it genuinely is
 * a different citation. The common real-world trigger for a changed verdict with
 * unedited document text is the cited source's own content changing between runs (a new
 * retraction, an updated abstract), not an edit to the document.
 */
export function matchClaims(before: ReportLike | undefined, after: ReportLike | undefined): MatchedClaim[] {
  const byKey = new Map<string, MatchedClaim>();
  for (const citation of before?.citations ?? []) {
    for (const claim of citation.claims ?? []) {
      const key = `${citation.raw_text}::${claim.claim_text}`;
      byKey.set(key, { key, citationText: citation.raw_text, before: { status: claim.status } });
    }
  }
  for (const citation of after?.citations ?? []) {
    for (const claim of citation.claims ?? []) {
      const key = `${citation.raw_text}::${claim.claim_text}`;
      const existing = byKey.get(key);
      if (existing) {
        existing.after = { status: claim.status };
      } else {
        byKey.set(key, { key, citationText: citation.raw_text, after: { status: claim.status } });
      }
    }
  }
  return Array.from(byKey.values());
}
