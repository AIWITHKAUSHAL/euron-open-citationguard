"""The mock source service answers at Crossref's own real path and envelope shape, so
CrossrefClient needs no special-casing to talk to it (see sources/client.py's and
mocksource/app.py's own docstrings)."""

from __future__ import annotations

from httpx import ASGITransport, AsyncClient

from citationguard.sources.client import parse_crossref_work
from mocksource.app import app


async def test_a_known_valid_doi_returns_crossref_shaped_json() -> None:
    async with AsyncClient(transport=ASGITransport(app), base_url="http://test") as client:
        response = await client.get("/works/10.1000/valid-paper")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["message"]["DOI"] == "10.1000/valid-paper"
    metadata = parse_crossref_work("10.1000/valid-paper", body["message"])
    assert metadata.is_retracted is False


async def test_a_retracted_doi_is_flagged_through_the_real_response_shape() -> None:
    async with AsyncClient(transport=ASGITransport(app), base_url="http://test") as client:
        response = await client.get("/works/10.1000/retracted-paper")
    assert response.status_code == 200
    metadata = parse_crossref_work("10.1000/retracted-paper", response.json()["message"])
    assert metadata.is_retracted is True
    assert metadata.retraction_source == "retraction-watch"


async def test_an_unknown_doi_answers_404() -> None:
    async with AsyncClient(transport=ASGITransport(app), base_url="http://test") as client:
        response = await client.get("/works/10.9999/never-existed")
    assert response.status_code == 404
