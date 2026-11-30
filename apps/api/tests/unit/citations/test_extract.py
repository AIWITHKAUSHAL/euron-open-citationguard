"""Deterministic citation extraction: DOI, bare URL and numbered reference-list line
patterns, from real sample text. No model call, no network."""

from __future__ import annotations

from citationguard.citations.extract import extract_citations
from citationguard.citations.schemas import CitationKind


def test_extracts_a_doi() -> None:
    text = "Smith showed this (see 10.1234/example.2024.001 for details)."
    citations = extract_citations(text)
    assert len(citations) == 1
    assert citations[0].kind == CitationKind.DOI
    assert citations[0].doi == "10.1234/example.2024.001"


def test_strips_trailing_punctuation_from_a_doi() -> None:
    text = "This is well established (10.1234/example.2024.002)."
    citations = extract_citations(text)
    assert citations[0].doi == "10.1234/example.2024.002"


def test_extracts_a_bare_url() -> None:
    text = "Full data is at https://example.com/data/report.pdf for review."
    citations = extract_citations(text)
    assert len(citations) == 1
    assert citations[0].kind == CitationKind.URL
    assert citations[0].url == "https://example.com/data/report.pdf"


def test_a_doi_url_is_reported_once_as_a_doi_not_also_as_a_url() -> None:
    text = "See https://doi.org/10.1234/example.2024.003 for the original study."
    citations = extract_citations(text)
    assert len(citations) == 1
    assert citations[0].kind == CitationKind.DOI
    assert citations[0].doi == "10.1234/example.2024.003"


def test_extracts_a_numbered_reference_line() -> None:
    text = "Some claim [1].\n\nReferences\n[1] Doe, J. A Study of Things, 2023."
    citations = extract_citations(text)
    reference_lines = [c for c in citations if c.kind == CitationKind.REFERENCE_LINE]
    assert len(reference_lines) == 1
    assert "Doe, J." in reference_lines[0].raw_text


def test_extracts_multiple_citations_in_document_order() -> None:
    text = (
        "First claim (10.1111/aaa.001). "
        "Second claim at https://example.com/second. "
        "Third claim (10.2222/bbb.002)."
    )
    citations = extract_citations(text)
    assert [c.doi or c.url for c in citations] == [
        "10.1111/aaa.001",
        "https://example.com/second",
        "10.2222/bbb.002",
    ]


def test_no_citations_in_plain_text() -> None:
    assert extract_citations("This document cites nothing at all.") == []


def test_citations_are_sorted_by_position() -> None:
    text = (
        "https://example.com/late appears before (10.1234/early.001) in text order? No: this later."
    )
    citations = extract_citations(text)
    positions = [c.position for c in citations]
    assert positions == sorted(positions)
