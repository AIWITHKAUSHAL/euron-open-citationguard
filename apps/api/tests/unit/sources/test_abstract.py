"""Crossref's ``abstract`` field, when present, is JATS-tagged text; parse_crossref_work
strips the tags to plain prose, since the claims domain checks a claim against prose, not
markup (see sources/client.py's _plain_abstract)."""

from __future__ import annotations

from citationguard.sources.client import parse_crossref_work


def test_jats_tags_are_stripped_from_the_abstract() -> None:
    message = {
        "DOI": "10.1234/x",
        "title": ["X"],
        "abstract": "<jats:p>The trial enrolled 240 participants.</jats:p>",
    }
    metadata = parse_crossref_work("10.1234/x", message)
    assert metadata.abstract == "The trial enrolled 240 participants."


def test_missing_abstract_is_none() -> None:
    message = {"DOI": "10.1234/x", "title": ["X"]}
    metadata = parse_crossref_work("10.1234/x", message)
    assert metadata.abstract is None


def test_blank_abstract_is_none_not_an_empty_string() -> None:
    message = {"DOI": "10.1234/x", "title": ["X"], "abstract": "<jats:p>   </jats:p>"}
    metadata = parse_crossref_work("10.1234/x", message)
    assert metadata.abstract is None


def test_non_string_abstract_is_none_not_an_error() -> None:
    message: dict[str, object] = {"DOI": "10.1234/x", "title": ["X"], "abstract": 12345}
    metadata = parse_crossref_work("10.1234/x", message)
    assert metadata.abstract is None
