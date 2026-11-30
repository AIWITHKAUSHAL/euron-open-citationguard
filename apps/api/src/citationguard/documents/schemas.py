"""Pydantic schemas for the documents domain."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import Field

from citationguard.core.schemas import ApiModel

# Plain text and Markdown only in 0.1.0 (see docs/PLAN.md's scope); PDF/DOCX are roadmap.
MAX_DOCUMENT_BYTES = 2_000_000


class DocumentVersionOut(ApiModel):
    id: uuid.UUID
    document_id: uuid.UUID
    version_number: int
    created_at: datetime


class DocumentOut(ApiModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    latest_version: DocumentVersionOut
    created_at: datetime


class DocumentCreate(ApiModel):
    name: str = Field(min_length=1, max_length=300)
    raw_text: str = Field(min_length=1, max_length=MAX_DOCUMENT_BYTES)


class DocumentVersionCreate(ApiModel):
    """Re-uploading content for an existing document (AC9: a new version, the past one
    never overwritten)."""

    raw_text: str = Field(min_length=1, max_length=MAX_DOCUMENT_BYTES)
