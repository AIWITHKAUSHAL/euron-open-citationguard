"""Parsing Crossref's real response shape, hand-constructed from fields confirmed
against the live API (GET https://api.crossref.org/works/{doi}), with no test depending
on network access. A retracted work's own record carries its retraction under
``updated-by`` with ``type: "retraction"``, most often sourced from Retraction Watch
(absorbed into Crossref's API in 2023); this is the exact shape confirmed live against
10.1021/am300292v, a published example of a retracted ACS Applied Materials paper."""

from __future__ import annotations

from citationguard.sources.client import parse_crossref_work


def test_parses_an_unretracted_work() -> None:
    message = {
        "DOI": "10.1234/example.2024.001",
        "type": "journal-article",
        "title": ["A Perfectly Ordinary Paper"],
        "publisher": "Example Publisher",
    }
    metadata = parse_crossref_work("10.1234/example.2024.001", message)
    assert metadata.doi == "10.1234/example.2024.001"
    assert metadata.title == "A Perfectly Ordinary Paper"
    assert metadata.is_retracted is False
    assert metadata.retraction_source is None


def test_parses_a_retracted_work_from_its_own_updated_by_field() -> None:
    message = {
        "DOI": "10.1021/am300292v",
        "type": "journal-article",
        "title": ["A Composite Bandage Study"],
        "updated-by": [
            {
                "DOI": "10.1021/acsami.9b11759",
                "type": "retraction",
                "label": "Retraction",
                "source": "retraction-watch",
                "updated": {"date-parts": [[2019, 7, 26]]},
            }
        ],
    }
    metadata = parse_crossref_work("10.1021/am300292v", message)
    assert metadata.is_retracted is True
    assert metadata.retraction_source == "retraction-watch"


def test_a_correction_in_updated_by_is_not_a_retraction() -> None:
    """A different update type (a correction, not a retraction) must not be mistaken
    for one: the source is real and stands, with an amendment, which is a different
    fact from having been withdrawn."""
    message = {
        "DOI": "10.1234/example.2024.002",
        "title": ["A Paper With a Correction"],
        "updated-by": [
            {"DOI": "10.1234/correction.001", "type": "correction", "source": "crossref"}
        ],
    }
    metadata = parse_crossref_work("10.1234/example.2024.002", message)
    assert metadata.is_retracted is False
    assert metadata.retraction_source is None


def test_missing_title_is_none_not_an_error() -> None:
    message: dict[str, object] = {"DOI": "10.1234/example.2024.003"}
    metadata = parse_crossref_work("10.1234/example.2024.003", message)
    assert metadata.title is None
    assert metadata.is_retracted is False


def test_raw_metadata_is_preserved_verbatim() -> None:
    message = {"DOI": "10.1234/example.2024.004", "title": ["X"], "publisher": "Y"}
    metadata = parse_crossref_work("10.1234/example.2024.004", message)
    assert metadata.raw == message
