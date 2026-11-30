"""Pydantic schemas for the reports domain."""

from __future__ import annotations

from citationguard.core.schemas import ApiModel
from citationguard.runs.schemas import VerificationRunDetailOut


class VerificationReportOut(ApiModel):
    """The run's full detail plus its opt-in composite score, always returned together
    (docs/PLAN.md's AC8: a composite score is never the only thing shown)."""

    run: VerificationRunDetailOut
    composite_score: float | None
