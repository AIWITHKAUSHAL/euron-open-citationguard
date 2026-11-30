"""Deterministic resolution: decide a citation's status (valid, broken, invalid,
retracted) with zero model calls. A judge is only ever asked to classify a claim
attributed to a citation that resolved here, never to decide whether the citation itself
is real (see docs/PLAN.md's Verification methodology: deterministic checks run first)."""

from __future__ import annotations

import httpx

from citationguard.citations.schemas import CitationKind, CitationStatus, ExtractedCitation
from citationguard.sources.client import SourceClient
from citationguard.sources.schemas import SourceMetadata


async def resolve_doi(
    client: SourceClient, doi: str
) -> tuple[CitationStatus, SourceMetadata | None]:
    """A DOI Crossref has no record of is INVALID (the citation names a source that, as
    far as the registry of record knows, does not exist). A DOI whose own record carries
    a retraction entry is RETRACTED, reported distinctly from INVALID: the source is
    real, was real when cited, and has since been withdrawn, which is a different fact
    for a reader to act on than a fabricated reference."""
    metadata = await client.lookup_doi(doi)
    if metadata is None:
        return CitationStatus.INVALID, None
    if metadata.is_retracted:
        return CitationStatus.RETRACTED, metadata
    return CitationStatus.VALID, metadata


async def resolve_url(http: httpx.AsyncClient, url: str) -> CitationStatus:
    """A URL is VALID if it answers with a non-error status (following redirects, since
    a moved-but-live page is still a real source), BROKEN if it times out, refuses the
    connection, or answers 4xx/5xx. There is no "retracted" concept for a bare URL
    (that is a DOI-registry fact); the worst a plain URL can be is broken."""
    try:
        response = await http.get(url, follow_redirects=True, timeout=10.0)
    except httpx.HTTPError:
        return CitationStatus.BROKEN
    return CitationStatus.VALID if response.status_code < 400 else CitationStatus.BROKEN


async def resolve_citation(
    citation: ExtractedCitation, source_client: SourceClient, http: httpx.AsyncClient
) -> tuple[CitationStatus, SourceMetadata | None]:
    if citation.kind == CitationKind.DOI and citation.doi:
        return await resolve_doi(source_client, citation.doi)
    if citation.kind == CitationKind.URL and citation.url:
        return await resolve_url(http, citation.url), None
    # A reference-list line has no resolvable target of its own in 0.1.0 (no citation
    # style parser yet to pull a DOI or URL out of it); it is reported INVALID, not
    # silently skipped, so a document's report accounts for every citation it found.
    return CitationStatus.INVALID, None
