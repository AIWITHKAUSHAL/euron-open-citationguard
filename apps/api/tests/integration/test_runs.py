"""A verification run end to end, against real Postgres, Redis, the mock source service
and the mock judge, exercising the acceptance criteria docs/PLAN.md states directly."""

from __future__ import annotations

import pytest

from tests.integration.conftest import Api

pytestmark = pytest.mark.integration

_DOCUMENT_TEXT = """\
In a randomized trial of 240 participants, the method correctly flagged 97 percent of \
fabricated references (10.1000/valid-paper).

A separate widely cited paper reports the same method flagged 97 percent of fabricated \
references across 240 participants (10.1000/contradicted-paper).

Earlier benchmarking exists but reports no further detail (10.1000/no-abstract-paper).

One frequently cited result in this area has since been withdrawn (10.1000/retracted-paper).

A commonly referenced dataset is unreachable (https://example.invalid/gone-dataset).

A claim attributes a result to a paper that does not exist (10.9999/never-registered).
"""


async def _upload_document(api: Api, name: str = "Survey") -> str:
    document = await api.ok(
        "POST",
        f"/api/v1/orgs/{api.org_id}/documents",
        {"name": name, "raw_text": _DOCUMENT_TEXT},
    )
    return document["id"]


async def _run_worker_once(api: Api) -> None:
    """Claims and runs exactly one queued verification run through the real worker code
    path, in-process against the same app and settings the test's own client talks to."""
    from citationguard.core.container import Container
    from citationguard.runs.models import VerificationRun
    from citationguard.runs.service import claim_next_run, run_verification

    container: Container = api.app.state.container
    async with container.db.sessionmaker() as session:
        run = await claim_next_run(session, "integration-test-worker")
        assert run is not None, "expected a queued run"
        await session.commit()
        run_id = run.id
    async with container.db.sessionmaker() as session:
        run = await session.get(VerificationRun, run_id)
        assert run is not None
        await run_verification(session, container.settings, container.http, run)


async def test_ac1_sdk_style_flow_verifies_a_document_out_of_the_box(api: Api) -> None:
    document_id = await _upload_document(api)
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    assert run["status"] == "queued"
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")
    assert detail["status"] == "completed"
    assert len(detail["citations"]) == 6


async def test_ac2_deterministic_classification_needs_zero_judge_calls_for_bad_citations(
    api: Api,
) -> None:
    document_id = await _upload_document(api, "AC2 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")

    by_doi_or_url = {
        (c["doi"] or c["url"]): c for c in detail["citations"] if c["kind"] != "reference_line"
    }
    assert by_doi_or_url["https://example.invalid/gone-dataset"]["status"] == "broken"
    assert by_doi_or_url["10.9999/never-registered"]["status"] == "invalid"
    for key in ("https://example.invalid/gone-dataset", "10.9999/never-registered"):
        for claim in by_doi_or_url[key]["claims"]:
            assert claim["status"] == "invalid_citation"
            # invalid_citation is decided with zero judge calls (AC2/AC5): no judge
            # response was ever stored for these claims.
            assert claim["judge_call"] is None

    # Exactly 3 citations in the document resolve VALID (valid-paper, contradicted-paper,
    # no-abstract-paper); only those ever reach the judge, one call each.
    judged = [
        claim
        for citation in detail["citations"]
        for claim in citation["claims"]
        if claim["judge_call"] is not None
    ]
    assert len(judged) == 3


async def test_ac3_valid_doi_resolves_with_real_metadata_from_the_mock_source(api: Api) -> None:
    document_id = await _upload_document(api, "AC3 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")
    valid = next(c for c in detail["citations"] if c["doi"] == "10.1000/valid-paper")
    assert valid["status"] == "valid"
    assert valid["resolved_title"] == "A Perfectly Ordinary Paper About Citation Verification"


async def test_ac4_retraction_is_flagged_distinctly_from_invalid(api: Api) -> None:
    document_id = await _upload_document(api, "AC4 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")
    retracted = next(c for c in detail["citations"] if c["doi"] == "10.1000/retracted-paper")
    fabricated = next(c for c in detail["citations"] if c["doi"] == "10.9999/never-registered")
    assert retracted["status"] == "retracted"
    assert fabricated["status"] == "invalid"
    assert retracted["status"] != fabricated["status"]


async def test_ac5_six_state_classification_boundary_cases(api: Api) -> None:
    document_id = await _upload_document(api, "AC5 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")
    by_doi_or_url = {
        (c["doi"] or c["url"]): c for c in detail["citations"] if c["kind"] != "reference_line"
    }

    def claim_status(key: str) -> str:
        claims = by_doi_or_url[key]["claims"]
        assert len(claims) == 1
        return str(claims[0]["status"])

    assert claim_status("10.1000/valid-paper") == "verified"
    assert claim_status("10.1000/contradicted-paper") == "contradicted"
    assert claim_status("10.1000/no-abstract-paper") == "unsupported"
    assert claim_status("10.1000/retracted-paper") == "invalid_citation"
    assert claim_status("https://example.invalid/gone-dataset") == "invalid_citation"
    assert claim_status("10.9999/never-registered") == "invalid_citation"


async def test_ac6_same_family_judge_warning_is_never_raised_for_the_mock_path(api: Api) -> None:
    """The demo/test judge provider is always "mock" and the document provider is always
    "other" in 0.1.0 (see runs/service.py), which the same-family check deliberately
    never flags; this proves the field is wired end to end and correctly false here."""
    document_id = await _upload_document(api, "AC6 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")
    judged_claims = [
        claim
        for citation in detail["citations"]
        for claim in citation["claims"]
        if claim["judge_call"] is not None
    ]
    assert len(judged_claims) == 3
    assert all(c["judge_call"]["is_same_family_as_document"] is False for c in judged_claims)


async def test_ac7_evidence_and_raw_judge_response_are_stored_and_retrievable(api: Api) -> None:
    document_id = await _upload_document(api, "AC7 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    detail = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}")

    valid = next(c for c in detail["citations"] if c["doi"] == "10.1000/valid-paper")
    claim = valid["claims"][0]
    assert claim["status"] == "verified"
    assert len(claim["evidence"]) == 1
    assert "97 percent" in claim["evidence"][0]["passage"]
    assert claim["judge_call"] is not None
    assert claim["judge_call"]["rubric_version"]
    assert claim["judge_call"]["raw_response"]

    retracted = next(c for c in detail["citations"] if c["doi"] == "10.1000/retracted-paper")
    retracted_claim = retracted["claims"][0]
    assert retracted_claim["status"] == "invalid_citation"
    assert retracted_claim["judge_call"] is None  # deterministic-only, no judge was called
    assert retracted_claim["evidence"] == []


async def test_ac8_report_always_shows_the_breakdown_alongside_any_composite_score(
    api: Api,
) -> None:
    document_id = await _upload_document(api, "AC8 doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    await _run_worker_once(api)
    report = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{run['id']}/report")
    assert report["composite_score"] is not None
    assert 0.0 <= report["composite_score"] <= 1.0
    assert len(report["run"]["citations"]) == 6
    total_claims = sum(len(c["claims"]) for c in report["run"]["citations"])
    assert total_claims >= 6

    csv_resp = await api.client.get(f"/api/v1/orgs/{api.org_id}/runs/{run['id']}/report.csv")
    assert csv_resp.status_code == 200
    assert "composite_score" in csv_resp.text
    assert "claim_status" in csv_resp.text


async def test_ac9_reverification_creates_a_new_run_version_without_overwriting(
    api: Api,
) -> None:
    document = await api.ok(
        "POST",
        f"/api/v1/orgs/{api.org_id}/documents",
        {
            "name": "Versioned doc",
            "raw_text": "A claim backed by one source (10.1000/valid-paper).",
        },
    )
    first_run = await api.ok(
        "POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document["id"]}
    )
    await _run_worker_once(api)

    new_version = await api.ok(
        "POST",
        f"/api/v1/orgs/{api.org_id}/documents/{document['id']}/versions",
        {"raw_text": "An edited claim backed by the same source (10.1000/valid-paper)."},
    )
    second_run = await api.ok(
        "POST",
        f"/api/v1/orgs/{api.org_id}/runs",
        {"document_id": document["id"], "document_version_id": new_version["id"]},
    )
    await _run_worker_once(api)

    refetched_first = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{first_run['id']}")
    refetched_second = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/runs/{second_run['id']}")
    assert refetched_first["document_version_id"] != refetched_second["document_version_id"]
    assert refetched_first["status"] == "completed"
    assert refetched_second["status"] == "completed"

    versions = await api.ok("GET", f"/api/v1/orgs/{api.org_id}/documents/{document['id']}/versions")
    assert len(versions) == 2


async def test_ac10_cross_org_404_on_documents_and_runs(api: Api) -> None:
    document_id = await _upload_document(api, "Tenant doc")
    run = await api.ok("POST", f"/api/v1/orgs/{api.org_id}/runs", {"document_id": document_id})
    other_org_id = "00000000-0000-0000-0000-000000000000"
    for path in (
        f"/api/v1/orgs/{other_org_id}/documents/{document_id}",
        f"/api/v1/orgs/{other_org_id}/runs/{run['id']}",
        f"/api/v1/orgs/{other_org_id}/runs/{run['id']}/report",
    ):
        resp = await api.client.get(path)
        assert resp.status_code == 404
