"""Claim evidence and classification: the one place a citation's resolution outcome
becomes a claim verdict (docs/PLAN.md's Verification methodology: deterministic checks
run first, a judge is only ever asked to classify a claim whose citation already
resolved).

An unresolved, invalid, broken or retracted citation's claim is always INVALID_CITATION
with zero judge calls (AC2, AC5): the reference itself could not be validated, which is a
stronger and different fact than anything a judge could add by reading an evidence
passage that was never retrieved. Only a VALID citation's claim is ever sent to a judge.
"""

from __future__ import annotations

from citationguard.citations.schemas import CitationStatus
from citationguard.sources.schemas import SourceMetadata
from citationguard.verifiers.judge import JudgeConfig, JudgeProvider, classify_claim
from citationguard.verifiers.schema import ClaimCase, ClassificationResult, ProviderFamily


def evidence_passage_for(
    citation_status: CitationStatus, metadata: SourceMetadata | None
) -> str | None:
    """The evidence passage available for a claim: a resolved DOI's abstract, or None for
    anything else (a bare URL has no structured abstract to retrieve in 0.1.0, and an
    unresolved citation never reaches this function at all, see classify_one below)."""
    if metadata is None:
        return None
    return metadata.abstract


async def classify_one(
    claim_text: str,
    citation_status: CitationStatus,
    evidence_passage: str | None,
    judge: JudgeProvider,
    judge_config: JudgeConfig,
    document_provider: ProviderFamily,
) -> ClassificationResult:
    """Classify one claim. A claim with no text at all (claims/extract.py found nothing
    to attribute to a reference-list line standing alone) is INCONCLUSIVE, not sent to a
    judge: there is nothing for a judge to assess, and that absence is itself a weaker,
    distinct fact from "fabricated" (AC5)."""
    if citation_status != CitationStatus.VALID:
        return ClassificationResult(status="invalid_citation")
    if not claim_text.strip():
        return ClassificationResult(status="inconclusive", reasoning="No claim text was extracted")
    case = ClaimCase(claim_text=claim_text, evidence_passage=evidence_passage)
    return await classify_claim(case, judge, judge_config, document_provider)
