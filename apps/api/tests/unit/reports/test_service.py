"""AC8: the Document Verification Report's composite score is always derived from the
same per-claim breakdown it is shown alongside, never computed independently. Pure
computation, no database."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from citationguard.reports.service import composite_score
from citationguard.runs.schemas import CitationOut, ClaimOut, VerificationRunDetailOut

_RUN_ID = uuid.uuid4()
_ORG_ID = uuid.uuid4()
_VERSION_ID = uuid.uuid4()


def _claim(status: str) -> ClaimOut:
    return ClaimOut(id=uuid.uuid4(), citation_id=uuid.uuid4(), claim_text="x", status=status)


def _detail(claims: list[ClaimOut]) -> VerificationRunDetailOut:
    citation = CitationOut(
        id=uuid.uuid4(),
        kind="doi",
        raw_text="10.1234/x",
        position=0,
        doi="10.1234/x",
        url=None,
        status="valid",
        resolved_title=None,
        claims=claims,
    )
    return VerificationRunDetailOut(
        id=_RUN_ID,
        organization_id=_ORG_ID,
        document_version_id=_VERSION_ID,
        status="completed",
        started_at=None,
        finished_at=None,
        created_at=datetime.now(UTC),
        citations=[citation],
    )


def test_score_is_none_when_there_are_no_claims() -> None:
    assert composite_score(_detail([])) is None


def test_all_verified_claims_score_one() -> None:
    detail = _detail([_claim("verified"), _claim("verified")])
    assert composite_score(detail) == 1.0


def test_all_contradicted_claims_score_zero() -> None:
    detail = _detail([_claim("contradicted"), _claim("invalid_citation")])
    assert composite_score(detail) == 0.0


def test_partially_supported_counts_as_half() -> None:
    detail = _detail([_claim("verified"), _claim("partially_supported")])
    assert composite_score(detail) == 0.75
