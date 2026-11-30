"""SQLAlchemy models for the sources domain: a process-wide cache of resolved source
metadata, keyed by DOI. Shared across every organization (DOI metadata is public,
published fact, not tenant data), so a second organization verifying the same citation
never re-fetches it within the staleness window."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from citationguard.core.db import Base


class SourceCache(Base):
    __tablename__ = "source_cache"
    doi: Mapped[str] = mapped_column(String(255), primary_key=True)
    title: Mapped[str | None] = mapped_column(String(1000))
    is_retracted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    retraction_source: Mapped[str | None] = mapped_column(String(200))
    raw_metadata: Mapped[dict[str, Any]] = mapped_column(nullable=False, default=dict)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
