"""SQLAlchemy models for the citations domain: citations found in a verification run,
the claims attributed to each one, the evidence retrieved for a claim, and the raw
judge calls made while classifying it.

A citation's extraction and deterministic resolution (this phase) are fully implemented;
``Claim``, ``Evidence`` and ``JudgeCall`` are schema only in this phase, built out by the
``runs``/``verifiers`` domains' own business logic in a later phase (see docs/PLAN.md)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from citationguard.core.db import Base, TimestampMixin, new_id

CLAIM_STATUSES = (
    "verified",
    "partially_supported",
    "unsupported",
    "contradicted",
    "invalid_citation",
    "inconclusive",
)


class Citation(TimestampMixin, Base):
    __tablename__ = "citations"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    verification_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("verification_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    doi: Mapped[str | None] = mapped_column(String(255))
    url: Mapped[str | None] = mapped_column(String(2048))
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    resolved_title: Mapped[str | None] = mapped_column(String(1000))


class Claim(TimestampMixin, Base):
    __tablename__ = "claims"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    citation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("citations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)


class Evidence(TimestampMixin, Base):
    __tablename__ = "evidence"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    claim_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True
    )
    passage: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048))


class JudgeCall(TimestampMixin, Base):
    """Raw request/response for audit (see docs/PLAN.md's Verification methodology: a
    judge call is always auditable, never a trust-me number)."""

    __tablename__ = "judge_calls"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    claim_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    rubric_version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_same_family_as_document: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    raw_request: Mapped[dict[str, Any]] = mapped_column(nullable=False, default=dict)
    raw_response: Mapped[dict[str, Any]] = mapped_column(nullable=False, default=dict)
    called_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
