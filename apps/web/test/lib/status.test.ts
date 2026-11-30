import { describe, expect, it } from "vitest";

import {
  citationStatusLabel,
  citationStatusTone,
  claimStatusLabel,
  claimStatusTone,
  isDeterministicOnly,
  isRunInProgress,
  runStatusLabel,
  runStatusTone,
} from "@/lib/status";

describe("citationStatusLabel and citationStatusTone", () => {
  it("labels every known citation status", () => {
    expect(citationStatusLabel("valid")).toBe("Valid");
    expect(citationStatusLabel("broken")).toBe("Broken");
    expect(citationStatusLabel("invalid")).toBe("Invalid");
    expect(citationStatusLabel("retracted")).toBe("Retracted");
  });

  it("falls back to the raw value for an unknown status", () => {
    expect(citationStatusLabel("made-up")).toBe("made-up");
  });

  it("tones retracted and invalid as danger, distinctly tracked but never merged", () => {
    expect(citationStatusTone("invalid")).toBe("danger");
    expect(citationStatusTone("retracted")).toBe("danger");
    expect(citationStatusTone("valid")).toBe("savings");
    expect(citationStatusTone("broken")).toBe("warning");
    expect(citationStatusTone("unknown")).toBe("neutral");
  });
});

describe("claimStatusLabel and claimStatusTone", () => {
  it("labels all six states", () => {
    expect(claimStatusLabel("verified")).toBe("Verified");
    expect(claimStatusLabel("partially_supported")).toBe("Partially supported");
    expect(claimStatusLabel("unsupported")).toBe("Unsupported");
    expect(claimStatusLabel("contradicted")).toBe("Contradicted");
    expect(claimStatusLabel("invalid_citation")).toBe("Invalid citation");
    expect(claimStatusLabel("inconclusive")).toBe("Inconclusive");
  });

  it("never tones inconclusive the same as contradicted or invalid_citation", () => {
    const inconclusive = claimStatusTone("inconclusive");
    expect(claimStatusTone("contradicted")).not.toBe(inconclusive);
    expect(claimStatusTone("invalid_citation")).not.toBe(inconclusive);
  });

  it("tones verified as savings", () => {
    expect(claimStatusTone("verified")).toBe("savings");
  });
});

describe("runStatusLabel, runStatusTone and isRunInProgress", () => {
  it("labels every known run status", () => {
    expect(runStatusLabel("queued")).toBe("Queued");
    expect(runStatusLabel("running")).toBe("Running");
    expect(runStatusLabel("completed")).toBe("Completed");
    expect(runStatusLabel("failed")).toBe("Failed");
  });

  it("tones completed as savings and failed as danger", () => {
    expect(runStatusTone("completed")).toBe("savings");
    expect(runStatusTone("failed")).toBe("danger");
    expect(runStatusTone("running")).toBe("info");
    expect(runStatusTone("queued")).toBe("neutral");
  });

  it("treats only queued and running as in progress", () => {
    expect(isRunInProgress("queued")).toBe(true);
    expect(isRunInProgress("running")).toBe(true);
    expect(isRunInProgress("completed")).toBe(false);
    expect(isRunInProgress("failed")).toBe(false);
  });
});

describe("isDeterministicOnly", () => {
  it("is true for an invalid_citation claim whose citation never resolved", () => {
    expect(isDeterministicOnly("invalid_citation", "broken")).toBe(true);
    expect(isDeterministicOnly("invalid_citation", "invalid")).toBe(true);
    expect(isDeterministicOnly("invalid_citation", "retracted")).toBe(true);
  });

  it("is false when the citation resolved, even if the claim status is invalid_citation", () => {
    expect(isDeterministicOnly("invalid_citation", "valid")).toBe(false);
  });

  it("is false for any claim status other than invalid_citation", () => {
    expect(isDeterministicOnly("verified", "broken")).toBe(false);
    expect(isDeterministicOnly("inconclusive", "invalid")).toBe(false);
  });
});
