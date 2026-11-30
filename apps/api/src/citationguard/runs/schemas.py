"""Pydantic schemas for the runs domain."""

from __future__ import annotations

import uuid
from datetime import datetime

from citationguard.core.schemas import ApiModel


class EvidenceOut(ApiModel):
    id: uuid.UUID
    passage: str
    source_url: str | None


class JudgeCallOut(ApiModel):
    id: uuid.UUID
    provider: str
    model: str
    rubric_version: str
    is_same_family_as_document: bool
    raw_request: dict[str, object]
    raw_response: dict[str, object]
    called_at: datetime


class ClaimOut(ApiModel):
    id: uuid.UUID
    citation_id: uuid.UUID
    claim_text: str
    status: str
    evidence: list[EvidenceOut] = []
    judge_call: JudgeCallOut | None = None


class CitationOut(ApiModel):
    id: uuid.UUID
    kind: str
    raw_text: str
    position: int
    doi: str | None
    url: str | None
    status: str
    resolved_title: str | None
    claims: list[ClaimOut] = []


class VerificationRunOut(ApiModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    document_version_id: uuid.UUID
    status: str
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


class VerificationRunDetailOut(VerificationRunOut):
    citations: list[CitationOut] = []


class VerificationRunCreate(ApiModel):
    document_id: uuid.UUID
    # Defaults to the document's latest version; set explicitly to re-verify a specific
    # past version (AC9's versioned re-verification never silently re-pins to latest).
    document_version_id: uuid.UUID | None = None
