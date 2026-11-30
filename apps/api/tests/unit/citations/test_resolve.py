"""Deterministic resolution: a citation's status decided with zero model calls, against
a fake SourceClient (no network) for DOIs and an httpx.MockTransport (no real network)
for bare URLs."""

from __future__ import annotations

import httpx

from citationguard.citations.resolve import resolve_doi, resolve_url
from citationguard.citations.schemas import CitationStatus
from citationguard.sources.schemas import SourceMetadata


class _FakeSourceClient:
    def __init__(self, known: dict[str, SourceMetadata]) -> None:
        self._known = known

    async def lookup_doi(self, doi: str) -> SourceMetadata | None:
        return self._known.get(doi)


async def test_a_known_unretracted_doi_resolves_valid() -> None:
    metadata = SourceMetadata(
        doi="10.1/x", title="X", abstract=None, is_retracted=False, retraction_source=None
    )
    client = _FakeSourceClient({"10.1/x": metadata})
    status, resolved = await resolve_doi(client, "10.1/x")
    assert status == CitationStatus.VALID
    assert resolved is metadata


async def test_an_unknown_doi_resolves_invalid() -> None:
    client = _FakeSourceClient({})
    status, resolved = await resolve_doi(client, "10.1/does-not-exist")
    assert status == CitationStatus.INVALID
    assert resolved is None


async def test_a_retracted_doi_resolves_retracted_not_invalid() -> None:
    """Retracted and invalid are deliberately distinct states (see docs/PLAN.md's AC4):
    a retracted source was once real and is now withdrawn, a fact a reader needs to
    know; an invalid one was never real at all."""
    metadata = SourceMetadata(
        doi="10.1/retracted",
        title="Y",
        abstract=None,
        is_retracted=True,
        retraction_source="retraction-watch",
    )
    client = _FakeSourceClient({"10.1/retracted": metadata})
    status, resolved = await resolve_doi(client, "10.1/retracted")
    assert status == CitationStatus.RETRACTED
    assert resolved is not None
    assert resolved.retraction_source == "retraction-watch"


def _http_with_transport(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler)


async def test_a_live_url_resolves_valid() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200)

    http = _http_with_transport(httpx.MockTransport(handler))
    status = await resolve_url(http, "https://example.com/paper")
    assert status == CitationStatus.VALID


async def test_a_404_url_resolves_broken() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    http = _http_with_transport(httpx.MockTransport(handler))
    status = await resolve_url(http, "https://example.com/missing")
    assert status == CitationStatus.BROKEN


async def test_a_connection_error_resolves_broken_not_an_exception() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    http = _http_with_transport(httpx.MockTransport(handler))
    status = await resolve_url(http, "https://example.com/unreachable")
    assert status == CitationStatus.BROKEN
