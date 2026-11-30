"""Deterministic stand-in for the Crossref REST API, used by citation resolution, the
demo and the integration test suite so none of them need network access.

Answers at the same real path Crossref exposes (``GET /works/{doi}``), with the same
response envelope (``{"status", "message-type", "message": {...}}``) and the same
``updated-by`` retraction shape a real retracted work's record carries (see
sources/client.py's docstring), so pointing CitationGuard's source base URL at Crossref's
real origin instead of this mock needs no code change (see core/config.py's
Settings.source_base_url and MOCK_SOURCE_URL).

A handful of fixed DOIs cover every deterministic classification path a test needs:

- ``10.1000/valid-paper``      a normal, unretracted work whose abstract genuinely
  supports the demo document's claim about it.
- ``10.1000/contradicted-paper``  a normal, unretracted work whose abstract states a
  different figure than the demo document's claim, for the CONTRADICTED classification.
- ``10.1000/no-abstract-paper``  a normal, unretracted work with no abstract at all, for
  the UNSUPPORTED classification (resolved, but no evidence either way).
- ``10.1000/retracted-paper``  a work whose own record carries an ``updated-by``
  retraction entry sourced from Retraction Watch.
- any other syntactically valid DOI                     404, "no record" (invalid citation).
"""

from __future__ import annotations

from fastapi import FastAPI, Response

app = FastAPI(title="citationguard mock source service")

_WORKS: dict[str, dict[str, object]] = {
    "10.1000/valid-paper": {
        "DOI": "10.1000/valid-paper",
        "type": "journal-article",
        "title": ["A Perfectly Ordinary Paper About Citation Verification"],
        "publisher": "Mock Publisher",
        "container-title": ["Journal of Mock Studies"],
        "abstract": (
            "<jats:p>In a randomized trial of 240 participants, the proposed citation "
            "verification method correctly flagged 97 percent of fabricated references, "
            "a substantial improvement over manual review.</jats:p>"
        ),
    },
    "10.1000/contradicted-paper": {
        "DOI": "10.1000/contradicted-paper",
        "type": "journal-article",
        "title": ["A Paper Whose Numbers Do Not Match What Gets Quoted"],
        "publisher": "Mock Publisher",
        "container-title": ["Journal of Mock Studies"],
        "abstract": (
            "<jats:p>Across 240 participants, the method correctly flagged only 61 "
            "percent of fabricated references, a modest improvement over manual review "
            "at best.</jats:p>"
        ),
    },
    "10.1000/no-abstract-paper": {
        "DOI": "10.1000/no-abstract-paper",
        "type": "journal-article",
        "title": ["A Real Paper Crossref Has No Abstract For"],
        "publisher": "Mock Publisher",
        "container-title": ["Journal of Mock Studies"],
    },
    "10.1000/retracted-paper": {
        "DOI": "10.1000/retracted-paper",
        "type": "journal-article",
        "title": ["A Paper That Was Later Retracted"],
        "publisher": "Mock Publisher",
        "container-title": ["Journal of Mock Studies"],
        "abstract": "<jats:p>This paper's central claim was later found unreproducible.</jats:p>",
        "updated-by": [
            {
                "DOI": "10.1000/retraction-notice",
                "type": "retraction",
                "label": "Retraction",
                "source": "retraction-watch",
                "updated": {"date-parts": [[2024, 1, 15]]},
            }
        ],
    },
}


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/works/{doi:path}")
async def get_work(doi: str, response: Response) -> dict[str, object]:
    work = _WORKS.get(doi)
    if work is None:
        response.status_code = 404
        return {"status": "not-found", "message-type": "work-not-found", "message": {}}
    return {"status": "ok", "message-type": "work", "message": work}
