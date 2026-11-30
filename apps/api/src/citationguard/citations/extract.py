"""Deterministic citation extraction from raw document text. No model call: a citation
is found by pattern, not by asking a language model to spot one.

0.1.0 covers three patterns, in order of how unambiguous they are: a DOI (the most
reliable anchor, resolvable against Crossref with no guessing), a bare URL, and a simple
structured reference-list line (``[1] Author, Title, Year``-shaped). Parsing real
citation styles (APA, MLA, Chicago, IEEE, Harvard, Vancouver) is explicitly a 0.1.0
limitation, not overclaimed here; see docs/PLAN.md's Roadmap.
"""

from __future__ import annotations

import re

from citationguard.citations.schemas import CitationKind, ExtractedCitation

# A DOI's own registered syntax (ISO 26324): "10." plus a 4+ digit registrant code, a
# slash, then a suffix the registrant controls. The suffix charset below covers every
# DOI issued in practice (letters, digits, and the handful of punctuation marks DOIs
# commonly carry); it is deliberately permissive rather than exhaustive, and extraction
# never claims a DOI matched this pattern "exists" on its own, only that it is
# shaped like a DOI, which is what makes it worth asking Crossref about at all.
_DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")

# A bare URL. Stops at the first quote, closing paren, or run of whitespace so it
# does not swallow trailing prose.
_URL_PATTERN = re.compile(r"https?://[^\s<>\"')\]]+")

# A simple numbered reference-list line: "[12] " at the start of a line, followed by
# free text. This catches a plain numbered bibliography; it does not parse the
# citation's internal structure (author/year/title fields), which is roadmap.
_REFERENCE_LINE_PATTERN = re.compile(r"^\[(\d+)\]\s+(.+)$", re.MULTILINE)

# A trailing punctuation mark a DOI or URL regex can over-match when the citation sits
# at the end of a sentence (e.g. "see https://example.com/paper.").
_TRAILING_PUNCTUATION = re.compile(r"[.,;:!?]+$")


def _strip_trailing_punctuation(text: str) -> str:
    text = _TRAILING_PUNCTUATION.sub("", text)
    # A DOI's suffix charset legitimately allows "(" and ")" (real DOIs contain them),
    # so a citation wrapped in prose parens, e.g. "(10.1234/example.001)", over-matches
    # the wrapper's own closing paren. Strip one only when it has no matching opening
    # paren inside the match itself, so a DOI genuinely containing balanced parens is
    # left untouched.
    while text.endswith(")") and text.count("(") < text.count(")"):
        text = text[:-1]
    return text


def extract_citations(text: str) -> list[ExtractedCitation]:
    """Find every DOI, bare URL and numbered reference line in ``text``. A span matched
    as a DOI is not also reported as a URL (a DOI is often written as
    ``https://doi.org/10....``), so each citation is extracted exactly once."""
    citations: list[ExtractedCitation] = []
    doi_spans: list[tuple[int, int]] = []

    for match in _DOI_PATTERN.finditer(text):
        raw = _strip_trailing_punctuation(match.group(0))
        doi_spans.append((match.start(), match.start() + len(raw)))
        citations.append(
            ExtractedCitation(
                kind=CitationKind.DOI, raw_text=raw, position=match.start(), doi=raw.lower()
            )
        )

    def _overlaps_doi(start: int, end: int) -> bool:
        return any(start < doi_end and end > doi_start for doi_start, doi_end in doi_spans)

    for match in _URL_PATTERN.finditer(text):
        raw = _strip_trailing_punctuation(match.group(0))
        end = match.start() + len(raw)
        if _overlaps_doi(match.start(), end):
            continue
        citations.append(
            ExtractedCitation(kind=CitationKind.URL, raw_text=raw, position=match.start(), url=raw)
        )

    for match in _REFERENCE_LINE_PATTERN.finditer(text):
        raw = match.group(0).strip()
        citations.append(
            ExtractedCitation(
                kind=CitationKind.REFERENCE_LINE, raw_text=raw, position=match.start()
            )
        )

    citations.sort(key=lambda c: c.position)
    return citations
