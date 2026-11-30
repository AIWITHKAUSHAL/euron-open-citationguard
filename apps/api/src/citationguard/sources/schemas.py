"""Data shapes for the sources domain, independent of any one provider's wire format."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class SourceMetadata:
    """A resolved source, normalized from whatever provider answered the lookup (real
    Crossref or the mock). ``is_retracted`` rides the same API call as the metadata
    lookup itself (Crossref's ``update-type: retraction`` field, absorbed from the
    Retraction Watch database in 2023), so checking it costs nothing extra.
    ``abstract`` is the claims domain's evidence passage: Crossref returns it (when the
    publisher supplied one) as JATS-tagged text (e.g. wrapped in ``<jats:p>``), already
    stripped to plain text here so a claim is always checked against prose, never markup.
    """

    doi: str
    title: str | None
    abstract: str | None
    is_retracted: bool
    retraction_source: str | None
    raw: dict[str, Any] = field(default_factory=dict)
