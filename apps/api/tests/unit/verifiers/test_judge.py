"""Judge-based claim classification against the mock judge: deterministic reproducibility
(same input, same verdict, no real network or model), and the structural same-family bias
mitigation (AC6)."""

from __future__ import annotations

import pytest

from citationguard.verifiers.judge import JudgeConfig, classify_claim
from citationguard.verifiers.mock_judge import MockJudgeProvider
from citationguard.verifiers.schema import ClaimCase


@pytest.mark.asyncio
async def test_a_claim_whose_numbers_match_the_evidence_is_verified() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(
        claim_text="The method flagged 97 percent of fabricated references.",
        evidence_passage="In a trial of 240 participants, the method correctly flagged 97 percent.",
    )
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.status == "verified"


@pytest.mark.asyncio
async def test_a_claim_whose_numbers_disagree_with_the_evidence_is_contradicted() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(
        claim_text="The method flagged 97 percent of fabricated references.",
        evidence_passage="In a trial of 240 participants, the method flagged only 61 percent.",
    )
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.status == "contradicted"


@pytest.mark.asyncio
async def test_a_claim_with_no_evidence_passage_is_unsupported() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="The method is highly accurate.", evidence_passage=None)
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.status == "unsupported"


@pytest.mark.asyncio
async def test_keyword_override_forces_partially_supported() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(
        claim_text="force-partially-supported: the method is somewhat accurate.",
        evidence_passage="The method shows mixed results across conditions.",
    )
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.status == "partially_supported"


@pytest.mark.asyncio
async def test_keyword_override_forces_inconclusive() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(
        claim_text="force-inconclusive: hard to tell either way.",
        evidence_passage="Some unrelated passage.",
    )
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.status == "inconclusive"


@pytest.mark.asyncio
async def test_same_family_warning_is_raised_when_judge_matches_document_provider() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="A claim.", evidence_passage="Supporting evidence for a claim.")
    result = await classify_claim(case, judge, JudgeConfig("openai", "gpt-judge"), "openai")
    assert result.same_family_warning is True


@pytest.mark.asyncio
async def test_same_family_warning_is_false_when_providers_differ() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="A claim.", evidence_passage="Supporting evidence for a claim.")
    result = await classify_claim(case, judge, JudgeConfig("anthropic", "claude-judge"), "openai")
    assert result.same_family_warning is False


@pytest.mark.asyncio
async def test_mock_provider_never_raises_the_same_family_warning() -> None:
    """A document with no declared provider ("other" in 0.1.0, see runs/service.py) is
    never compared against the mock provider as if it were a real match."""
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="A claim.", evidence_passage="Supporting evidence for a claim.")
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "mock")
    assert result.same_family_warning is False


@pytest.mark.asyncio
async def test_raw_response_and_rubric_version_are_always_stored_for_a_judge_call() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="A claim.", evidence_passage="Evidence.")
    result = await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert result.raw_judge_response is not None
    assert result.rubric_version is not None
    assert result.judge_prompt is not None


@pytest.mark.asyncio
async def test_call_count_is_tracked_on_the_mock_judge_instance() -> None:
    judge = MockJudgeProvider()
    case = ClaimCase(claim_text="A claim.", evidence_passage="Evidence.")
    assert judge.call_count == 0
    await classify_claim(case, judge, JudgeConfig("mock", "mock-judge"), "other")
    assert judge.call_count == 1
