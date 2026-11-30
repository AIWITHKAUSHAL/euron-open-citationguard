"""The Document Verification Report: every claim with its status, its citation, and its
evidence, as JSON (reusing runs.service.get_run_detail directly, since the report is
exactly a run's full result, not a separate aggregate) or CSV. A composite score is an
opt-in extra, always computed alongside the per-claim breakdown it is derived from, never
returned alone (docs/PLAN.md's AC8)."""

from __future__ import annotations

import csv
import io
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from citationguard.runs.schemas import VerificationRunDetailOut
from citationguard.runs.service import get_run_detail

_SCORED_STATUSES = {"verified": 1.0, "partially_supported": 0.5}


def composite_score(detail: VerificationRunDetailOut) -> float | None:
    """The fraction of claims scored as fully or partially supported, across every
    citation in the run. None when the run has no claims at all (nothing to score),
    rather than a misleading 0.0 or 1.0 (AC8: always shown with the breakdown, never
    computed from an empty set as if it meant something)."""
    claims = [claim for citation in detail.citations for claim in citation.claims]
    if not claims:
        return None
    total = sum(_SCORED_STATUSES.get(c.status, 0.0) for c in claims)
    return total / len(claims)


async def report_json(
    session: AsyncSession, organization_id: uuid.UUID, run_id: uuid.UUID
) -> tuple[VerificationRunDetailOut, float | None]:
    detail = await get_run_detail(session, organization_id, run_id)
    return detail, composite_score(detail)


async def report_csv(session: AsyncSession, organization_id: uuid.UUID, run_id: uuid.UUID) -> str:
    detail, score = await report_json(session, organization_id, run_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "citation_kind",
            "citation_raw_text",
            "citation_status",
            "claim_text",
            "claim_status",
            "evidence_passage",
        ]
    )
    for citation in detail.citations:
        for claim in citation.claims:
            evidence_text = " | ".join(e.passage for e in claim.evidence)
            writer.writerow(
                [
                    citation.kind,
                    citation.raw_text,
                    citation.status,
                    claim.claim_text,
                    claim.status,
                    evidence_text,
                ]
            )
    writer.writerow([])
    writer.writerow(["composite_score", "" if score is None else f"{score:.4f}"])
    return buffer.getvalue()
