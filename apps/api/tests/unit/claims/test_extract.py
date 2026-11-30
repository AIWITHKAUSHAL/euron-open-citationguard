"""Factual-claim extraction: the sentence a citation is attached to, from real sample
text. No model call, no network."""

from __future__ import annotations

from citationguard.claims.extract import claim_text_for_citation


def test_extracts_the_sentence_containing_the_citation() -> None:
    text = "The method flagged 97 percent of fabricated references (10.1234/example.001). Next."
    position = text.index("(10.1234/example.001)")
    claim = claim_text_for_citation(text, position, "10.1234/example.001")
    assert "97 percent" in claim
    assert "10.1234/example.001" not in claim


def test_the_parenthesized_markers_own_empty_wrapper_is_not_left_dangling() -> None:
    """citation_raw_text is only the DOI/URL itself, never the prose wrapper around it
    (see citations/extract.py), so removing it from "references (10.1234/x)." must not
    leave a bare "()" as if it were part of the claim's own words."""
    text = "The method flagged 97 percent of fabricated references (10.1234/example.001)."
    position = text.index("(10.1234/example.001)")
    claim = claim_text_for_citation(text, position, "10.1234/example.001")
    assert claim == "The method flagged 97 percent of fabricated references."


def test_falls_back_to_the_previous_sentence_for_a_bare_reference_marker() -> None:
    text = "The method flagged most fabricated references. [1]"
    position = text.index("[1]")
    claim = claim_text_for_citation(text, position, "[1]")
    assert "flagged most fabricated references" in claim


def test_multiple_citations_in_the_same_sentence_share_its_claim_text() -> None:
    text = "The result held across two studies (10.1111/a.001)(10.2222/b.002)."
    first = text.index("(10.1111/a.001)")
    second = text.index("(10.2222/b.002)")
    claim_one = claim_text_for_citation(text, first, "10.1111/a.001")
    claim_two = claim_text_for_citation(text, second, "10.2222/b.002")
    assert "The result held across two studies" in claim_one
    assert "The result held across two studies" in claim_two


def test_empty_sentence_with_no_prior_sentence_yields_empty_claim() -> None:
    text = "[1]"
    claim = claim_text_for_citation(text, 0, "[1]")
    assert claim == ""
