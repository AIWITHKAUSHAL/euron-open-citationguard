import { describe, expect, it } from "vitest";

import { matchClaims } from "@/features/runs/match-claims";

describe("matchClaims", () => {
  it("matches a claim present in both runs by citation text and claim text", () => {
    const before = {
      citations: [{ raw_text: "10.1000/valid-paper", claims: [{ claim_text: "flagged 97 percent", status: "verified" }] }],
    };
    const after = {
      citations: [{ raw_text: "10.1000/valid-paper", claims: [{ claim_text: "flagged 97 percent", status: "contradicted" }] }],
    };
    const result = matchClaims(before, after);
    expect(result).toHaveLength(1);
    expect(result[0]).toMatchObject({
      citationText: "10.1000/valid-paper",
      before: { status: "verified" },
      after: { status: "contradicted" },
    });
  });

  it("marks a claim only in the earlier run as removed (no after)", () => {
    const before = {
      citations: [{ raw_text: "10.1000/gone-paper", claims: [{ claim_text: "some claim", status: "verified" }] }],
    };
    const after = { citations: [] };
    const [match] = matchClaims(before, after);
    expect(match).toBeDefined();
    expect(match?.before).toBeDefined();
    expect(match?.after).toBeUndefined();
  });

  it("marks a claim only in the later run as added (no before)", () => {
    const before = { citations: [] };
    const after = {
      citations: [{ raw_text: "10.1000/new-paper", claims: [{ claim_text: "a new claim", status: "inconclusive" }] }],
    };
    const [match] = matchClaims(before, after);
    expect(match).toBeDefined();
    expect(match?.before).toBeUndefined();
    expect(match?.after?.status).toBe("inconclusive");
  });

  it("handles both reports being undefined without throwing", () => {
    expect(matchClaims(undefined, undefined)).toEqual([]);
  });

  it("keeps two different claims under the same citation distinct", () => {
    const before = {
      citations: [
        {
          raw_text: "10.1000/valid-paper",
          claims: [
            { claim_text: "claim one", status: "verified" },
            { claim_text: "claim two", status: "unsupported" },
          ],
        },
      ],
    };
    const result = matchClaims(before, before);
    expect(result).toHaveLength(2);
  });
});
