"""A deterministic, in-process JudgeProvider for unit tests: no HTTP, no event loop
dependency on a running mock service, just the same classification convention the real
mockai service uses (see mockai/app.py's module docstring), so a unit test can assert on
an exact status without any network at all. Call count is tracked on the instance, the
exact mechanism AC2's "zero judge calls for deterministic citations" test needs.
"""

from __future__ import annotations

import json
import re

from citationguard.verifiers.schema import ProviderFamily

_KEYWORD_OVERRIDE: list[tuple[str, str]] = [
    ("force-verified", "verified"),
    ("force-partially-supported", "partially_supported"),
    ("force-unsupported", "unsupported"),
    ("force-contradicted", "contradicted"),
    ("force-inconclusive", "inconclusive"),
]

_NUMBER = re.compile(r"\d+(?:\.\d+)?")
# A number immediately followed by "percent" or "%" is the figure a claim is actually
# making ("flagged 97 percent"); an incidental number elsewhere in the same sentence
# (e.g. a shared sample size, "240 participants") must never mask a contradiction on the
# figure that is the claim's actual point, so percentage figures are checked first and
# take priority over the full, unfiltered number set.
_PERCENT = re.compile(r"\d+(?:\.\d+)?\s*(?:percent|%)")


def classify_for_prompt(prompt: str) -> tuple[str, str]:
    """The same convention mockai.app uses: a keyword anywhere in the claim text picks a
    fixed status, so a test can control exactly what the mock judge returns by writing a
    claim that contains one of these words. Absent a keyword, a simple numeric-overlap
    heuristic between the claim and the evidence passage decides verified vs.
    contradicted vs. unsupported."""
    lowered = prompt.lower()
    for keyword, status in _KEYWORD_OVERRIDE:
        if keyword in lowered:
            return status, f"mock judge forced {status} by the '{keyword}' keyword"

    claim_match = re.search(r"claim:\s*(.+?)\n", prompt, re.IGNORECASE)
    evidence_match = re.search(r"evidence passage:\s*(.+?)\n\n", prompt, re.IGNORECASE | re.DOTALL)
    claim_text = claim_match.group(1) if claim_match else ""
    evidence_text = evidence_match.group(1) if evidence_match else ""

    if not evidence_text.strip():
        return "unsupported", "mock judge found no evidence passage to check the claim against"

    claim_percents = set(_NUMBER.findall(" ".join(_PERCENT.findall(claim_text))))
    evidence_percents = set(_NUMBER.findall(" ".join(_PERCENT.findall(evidence_text))))
    if claim_percents and evidence_percents:
        if claim_percents & evidence_percents:
            return "verified", "mock judge found the claim's percentage in the evidence passage"
        return (
            "contradicted",
            "mock judge found the evidence states a different percentage than the claim",
        )

    claim_numbers = set(_NUMBER.findall(claim_text))
    evidence_numbers = set(_NUMBER.findall(evidence_text))
    if not claim_numbers:
        claim_words = set(re.findall(r"[a-z]{5,}", claim_text.lower()))
        evidence_words = set(re.findall(r"[a-z]{5,}", evidence_text.lower()))
        if claim_words & evidence_words:
            return "verified", "mock judge found the claim's subject matter in the evidence"
        return "unsupported", "mock judge found no overlap between the claim and the evidence"

    if claim_numbers & evidence_numbers:
        return "verified", "mock judge found the claim's figures in the evidence passage"
    return "contradicted", "mock judge found the evidence states a different figure than the claim"


class MockJudgeProvider:
    provider: ProviderFamily = "mock"

    def __init__(self) -> None:
        self.call_count = 0

    async def complete(self, prompt: str, *, model: str) -> tuple[str, str]:
        self.call_count += 1
        status, reasoning = classify_for_prompt(prompt)
        raw = json.dumps({"status": status, "reasoning": reasoning})
        return model, raw
