import { describe, expect, it } from "vitest";

import {
  citationKindLabel,
  formatDate,
  formatDateTime,
  formatNumber,
  formatRelative,
  initials,
  truncateMiddle,
} from "@/lib/format";

describe("formatNumber", () => {
  it("formats an integer with thousands separators", () => {
    expect(formatNumber(14923)).toBe("14,923");
  });

  it("returns n/a for null, undefined or a non-finite value", () => {
    expect(formatNumber(null)).toBe("n/a");
    expect(formatNumber(undefined)).toBe("n/a");
    expect(formatNumber(Number.NaN)).toBe("n/a");
    expect(formatNumber(Number.POSITIVE_INFINITY)).toBe("n/a");
  });

  it("formats zero as 0, not n/a", () => {
    expect(formatNumber(0)).toBe("0");
  });
});

describe("formatDateTime and formatDate", () => {
  it("returns n/a for a null, undefined or unparsable value", () => {
    expect(formatDateTime(null)).toBe("n/a");
    expect(formatDateTime(undefined)).toBe("n/a");
    expect(formatDateTime("not a date")).toBe("n/a");
    expect(formatDate(null)).toBe("n/a");
    expect(formatDate("not a date")).toBe("n/a");
  });

  it("formats a real ISO timestamp", () => {
    expect(formatDateTime("2026-03-05T14:30:00Z")).toMatch(/Mar 5/);
    expect(formatDate("2026-03-05T14:30:00Z")).toBe("Mar 5, 2026");
  });
});

describe("formatRelative", () => {
  const now = new Date("2026-03-05T12:00:00Z");

  it("returns Never for a null or undefined value", () => {
    expect(formatRelative(null, now)).toBe("Never");
    expect(formatRelative(undefined, now)).toBe("Never");
  });

  it("returns n/a for an unparsable value", () => {
    expect(formatRelative("not a date", now)).toBe("n/a");
  });

  it("says just now for anything under 45 seconds old", () => {
    expect(formatRelative("2026-03-05T11:59:30Z", now)).toBe("just now");
  });

  it("formats minutes, hours and days ago", () => {
    expect(formatRelative("2026-03-05T11:55:00Z", now)).toBe("5m ago");
    expect(formatRelative("2026-03-05T09:00:00Z", now)).toBe("3h ago");
    expect(formatRelative("2026-03-03T12:00:00Z", now)).toBe("2d ago");
  });

  it("falls back to a plain date past two weeks", () => {
    expect(formatRelative("2026-01-01T12:00:00Z", now)).toBe(formatDate("2026-01-01T12:00:00Z"));
  });

  it("formats a future timestamp as in X", () => {
    expect(formatRelative("2026-03-05T12:05:00Z", now)).toBe("in 5m");
  });
});

describe("initials", () => {
  it("takes the first letter of the first and last word", () => {
    expect(initials("Avery Chen")).toBe("AC");
  });

  it("takes one letter for a single-word name", () => {
    expect(initials("Avery")).toBe("A");
  });

  it("returns ? for an empty, null or undefined name", () => {
    expect(initials("")).toBe("?");
    expect(initials(null)).toBe("?");
    expect(initials(undefined)).toBe("?");
    expect(initials("   ")).toBe("?");
  });

  it("collapses extra whitespace between names", () => {
    expect(initials("  Avery   Chen  ")).toBe("AC");
  });
});

describe("citationKindLabel", () => {
  it("labels every known citation kind", () => {
    expect(citationKindLabel("doi")).toBe("DOI");
    expect(citationKindLabel("url")).toBe("URL");
    expect(citationKindLabel("reference_line")).toBe("Reference line");
  });

  it("falls back to the raw value for an unknown kind", () => {
    expect(citationKindLabel("made-up")).toBe("made-up");
  });
});

describe("truncateMiddle", () => {
  it("returns the value unchanged when it fits", () => {
    expect(truncateMiddle("10.1000/short", 60)).toBe("10.1000/short");
  });

  it("shortens a long value from the middle, keeping both ends", () => {
    const long = "https://example.com/" + "a".repeat(80) + "/paper";
    const result = truncateMiddle(long, 40);
    expect(result.length).toBeLessThanOrEqual(40);
    expect(result.startsWith("https://")).toBe(true);
    expect(result.endsWith("paper")).toBe(true);
    expect(result).toContain("…");
  });
});
