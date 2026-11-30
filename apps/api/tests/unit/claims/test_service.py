"""AC5: the six-state claim classification, one test per state's boundary case. A claim
attributed to anything other than a VALID citation is always invalid_citation with zero
judge calls (AC2); only a resolved claim with no text, or one whose citation resolved,
ever reaches the judge."""

from __future__ import annotations

import pytest

from citationguard.citations.schemas import CitationStatus
from citationguard.claims.service import classify_one, evidence_passage_for
from citationguard.sources.schemas import SourceMetadata
from citationguard.verifiers.judge import JudgeConfig
from citationguard.verifiers.mock_judge import MockJudgeProvider

_CONFIG = JudgeConfig("mock", "mock-judge")


@pytest.mark.asyncio
async def test_a_broken_citation_is_invalid_citation_with_zero_judge_calls() -> None:
    judge = MockJudgeProvider()
    result = await classify_one("Some claim.", CitationStatus.BROKEN, None, judge, _CONFIG, "other")
    assert result.status == "invalid_citation"
    assert judge.call_count == 0
    assert result.raw_judge_response is None


@pytest.mark.asyncio
async def test_an_invalid_citation_is_invalid_citation_with_zero_judge_calls() -> None:
    judge = MockJudgeProvider()
    result = await classify_one(
        "Some claim.", CitationStatus.INVALID, None, judge, _CONFIG, "other"
    )
    assert result.status == "invalid_citation"
    assert judge.call_count == 0


@pytest.mark.asyncio
async def test_a_retracted_citation_is_invalid_citation_with_zero_judge_calls() -> None:
    """Retracted is a distinct deterministic fact from "fabricated", but it still means
    no judge should assess the claim against a withdrawn source (docs/PLAN.md's AC4/AC5:
    retracted is reported as its own citation status, and any claim attached to it is
    invalid_citation, never silently treated as if it were still verifiable)."""
    judge = MockJudgeProvider()
    result = await classify_one(
        "Some claim.", CitationStatus.RETRACTED, None, judge, _CONFIG, "other"
    )
    assert result.status == "invalid_citation"
    assert judge.call_count == 0


@pytest.mark.asyncio
async def test_a_valid_citation_with_no_claim_text_is_inconclusive_with_zero_judge_calls() -> None:
    judge = MockJudgeProvider()
    result = await classify_one("", CitationStatus.VALID, "Some evidence.", judge, _CONFIG, "other")
    assert result.status == "inconclusive"
    assert judge.call_count == 0


@pytest.mark.asyncio
async def test_a_valid_citation_with_supporting_evidence_is_verified() -> None:
    judge = MockJudgeProvider()
    result = await classify_one(
        "The trial enrolled 240 participants.",
        CitationStatus.VALID,
        "The randomized trial enrolled 240 participants across three sites.",
        judge,
        _CONFIG,
        "other",
    )
    assert result.status == "verified"
    assert judge.call_count == 1


@pytest.mark.asyncio
async def test_a_valid_citation_with_contradicting_evidence_is_contradicted() -> None:
    judge = MockJudgeProvider()
    result = await classify_one(
        "The trial enrolled 240 participants.",
        CitationStatus.VALID,
        "The randomized trial enrolled 60 participants across three sites.",
        judge,
        _CONFIG,
        "other",
    )
    assert result.status == "contradicted"
    assert judge.call_count == 1


@pytest.mark.asyncio
async def test_a_valid_citation_with_no_evidence_passage_is_unsupported() -> None:
    """A resolved DOI whose Crossref record has no abstract: the citation is real and
    valid, but there is nothing to check the claim against (docs/PLAN.md's AC5:
    unsupported is "no evidence either way", distinct from contradicted or invalid)."""
    judge = MockJudgeProvider()
    result = await classify_one(
        "The method is highly accurate.", CitationStatus.VALID, None, judge, _CONFIG, "other"
    )
    assert result.status == "unsupported"
    assert judge.call_count == 1


def test_evidence_passage_for_is_none_when_no_metadata_was_resolved() -> None:
    assert evidence_passage_for(CitationStatus.INVALID, None) is None


def test_evidence_passage_for_returns_the_resolved_abstract() -> None:
    metadata = SourceMetadata(
        doi="10.1234/x",
        title="X",
        abstract="The abstract text.",
        is_retracted=False,
        retraction_source=None,
    )
    assert evidence_passage_for(CitationStatus.VALID, metadata) == "The abstract text."
