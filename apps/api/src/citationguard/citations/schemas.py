"""Data shapes for the citations domain, independent of persistence."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class CitationKind(StrEnum):
    DOI = "doi"
    URL = "url"
    REFERENCE_LINE = "reference_line"


class CitationStatus(StrEnum):
    """Resolved with zero model calls: whether the citation itself points somewhere
    real, before any claim attributed to it is checked against that source's content."""

    VALID = "valid"
    BROKEN = "broken"
    INVALID = "invalid"
    RETRACTED = "retracted"


@dataclass(frozen=True, slots=True)
class ExtractedCitation:
    """A citation found in a document's raw text, before resolution."""

    kind: CitationKind
    raw_text: str
    position: int  # character offset into the document, for highlighting in the report
    doi: str | None = None
    url: str | None = None
