"""Deterministic factual-claim extraction: find the sentence a citation is attached to.

0.1.0's extraction is intentionally simple (see docs/PLAN.md's scope): the sentence that
contains the citation marker, or, if the marker sits at the very end of its own sentence
with nothing else in it (e.g. a reference-list-style "[12]." on its own), the sentence
immediately before it, since that is the sentence actually making the claim the citation
backs. A document is searched for sentence boundaries once; multiple citations in the
same sentence (e.g. "X and Y [1][2].") each get that same sentence as their claim text,
since the claim being made is the same sentence's, not an arbitrary split of it.
"""

from __future__ import annotations

import re

_SENTENCE_END = re.compile(r"[.!?](?:\s+|\Z)")


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    """Every sentence's (start, end) character span in ``text``, covering the whole
    string with no gaps, so every position in the document falls inside exactly one
    span."""
    spans: list[tuple[int, int]] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        spans.append((start, match.end()))
        start = match.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


_EMPTY_WRAPPER = re.compile(r"\s*[([]\s*[)\]]")


def claim_text_for_citation(text: str, citation_position: int, citation_raw_text: str) -> str:
    """The factual claim attributed to a citation at ``citation_position``: the sentence
    containing it, trimmed of the citation marker itself and surrounding whitespace, so
    the judge classifies the claim's own words, not the citation syntax. Falls back to
    the previous sentence when the containing sentence is nothing but the marker (a
    reference-list line standing alone has no claim of its own to extract; 0.1.0 reports
    an empty claim in that case, extracted faithfully rather than invented)."""
    spans = _sentence_spans(text)
    containing = next(
        ((s, e) for s, e in spans if s <= citation_position < e), (citation_position, len(text))
    )
    sentence = text[containing[0] : containing[1]]
    without_marker = sentence.replace(citation_raw_text, "")
    # citation_raw_text is only the DOI/URL itself (extract.py never includes the prose
    # wrapper it sits in), so removing it from "references (10.1000/x)." leaves a dangling
    # empty "()" the judge would otherwise see as part of the claim's own words.
    without_marker = _EMPTY_WRAPPER.sub("", without_marker).strip()
    if without_marker:
        return without_marker

    index = spans.index(containing)
    if index > 0:
        return text[spans[index - 1][0] : spans[index - 1][1]].strip()
    return ""
