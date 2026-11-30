"""Crossref client: resolves a DOI to normalized metadata, including whether it has been
retracted. Behind a Protocol so the mock service (``mocksource``) and the real Crossref
API are interchangeable through configuration alone (``Settings.source_base_url``), the
same convention every external-dependency integration in this program follows.

Crossref's REST API is free and unauthenticated. The "polite pool" convention (a contact
identified through ``mailto`` on every request) gets a higher rate limit than anonymous
calls; see https://github.com/CrossRef/rest-api-doc#etiquette.

A DOI's own record carries any retraction notice under ``updated-by``: an entry with
``type: "retraction"`` means this exact work has been retracted, most often with
``source: "retraction-watch"`` since Crossref absorbed the full Retraction Watch database
in 2023. Checking retraction status is therefore the same API call as resolving the DOI's
metadata at all, not a separate lookup.
"""

from __future__ import annotations

import re
from typing import Protocol

import httpx

from citationguard.sources.schemas import SourceMetadata


class SourceClient(Protocol):
    async def lookup_doi(self, doi: str) -> SourceMetadata | None:
        """Resolve a DOI to its metadata, or None if Crossref has no record of it."""
        ...


_JATS_TAG = re.compile(r"</?jats:[^>]*>")


def _plain_abstract(raw: object) -> str | None:
    """Crossref's ``abstract`` field, when a publisher supplied one, is JATS-tagged text
    (e.g. ``<jats:p>...</jats:p>``); the claims domain checks a claim against prose, not
    markup, so the tags are stripped here, once, at the one place every caller's evidence
    passage comes from."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    return _JATS_TAG.sub("", raw).strip() or None


def parse_crossref_work(doi: str, message: dict[str, object]) -> SourceMetadata:
    title_list = message.get("title")
    title = title_list[0] if isinstance(title_list, list) and title_list else None
    abstract = _plain_abstract(message.get("abstract"))

    is_retracted = False
    retraction_source: str | None = None
    updated_by = message.get("updated-by")
    if isinstance(updated_by, list):
        for entry in updated_by:
            if isinstance(entry, dict) and entry.get("type") == "retraction":
                is_retracted = True
                source = entry.get("source")
                retraction_source = source if isinstance(source, str) else None
                break

    return SourceMetadata(
        doi=doi,
        title=title,
        abstract=abstract,
        is_retracted=is_retracted,
        retraction_source=retraction_source,
        raw=dict(message),
    )


class CrossrefClient:
    """Real implementation: calls ``GET /works/{doi}`` on Crossref (or the mock service,
    which speaks the identical response shape at the same path)."""

    def __init__(self, http: httpx.AsyncClient, base_url: str, contact_email: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._contact_email = contact_email

    async def lookup_doi(self, doi: str) -> SourceMetadata | None:
        response = await self._http.get(
            f"{self._base_url}/works/{doi}",
            params={"mailto": self._contact_email},
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        body = response.json()
        message = body.get("message")
        if not isinstance(message, dict):
            return None
        return parse_crossref_work(doi, message)
