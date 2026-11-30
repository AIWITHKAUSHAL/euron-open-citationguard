"""The shared shapes the judge-based claim classifier produces and consumes. Imported by
the API, the worker and the SDK, so a claim classified locally by the SDK and one
classified by the worker apply byte-identical logic (see docs/PLAN.md's architecture
section)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ProviderFamily = Literal["openai", "anthropic", "mock", "other"]

CLAIM_STATUSES = (
    "verified",
    "partially_supported",
    "unsupported",
    "contradicted",
    "invalid_citation",
    "inconclusive",
)
ClaimStatus = Literal[
    "verified",
    "partially_supported",
    "unsupported",
    "contradicted",
    "invalid_citation",
    "inconclusive",
]


@dataclass(frozen=True, slots=True)
class ClaimCase:
    """One claim's worth of input needed to classify it: the extracted claim text, and
    the evidence passage retrieved for the citation it is attributed to (``None`` when
    the citation resolved but carried no retrievable passage, e.g. a Crossref record with
    no abstract)."""

    claim_text: str
    evidence_passage: str | None


@dataclass(frozen=True, slots=True)
class ClassificationResult:
    """One claim's verdict. ``rubric_version`` and ``raw_judge_response`` are ``None``
    when no judge was called at all (the citation itself did not resolve, so the claim is
    ``invalid_citation`` by construction, see docs/PLAN.md's AC2/AC5); both are always
    populated when a judge was actually called, so a verdict can be audited, not just
    trusted (AC7)."""

    status: ClaimStatus
    reasoning: str = ""
    rubric_version: str | None = None
    judge_model: str | None = None
    judge_provider: ProviderFamily | None = None
    judge_prompt: str | None = None
    raw_judge_response: str | None = None
    same_family_warning: bool = False
