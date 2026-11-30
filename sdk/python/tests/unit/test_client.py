"""CitationGuard's request shapes against httpx.MockTransport: no real server, no
network socket, verifying exactly what this client sends and how it interprets a
response, the same discipline this program's other SDKs' own test_client.py uses. The
server side's own business logic (extraction, resolution, classification, tenant
isolation) is covered by apps/api's real integration tests, not duplicated here.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import httpx
import pytest

from citationguard_sdk import CitationGuard, CitationGuardApiError, RunTimeoutError


def _client(handler: Callable[[httpx.Request], httpx.Response]) -> CitationGuard:
    return CitationGuard(
        api_url="http://fake-citationguard",
        api_key="cgk_test_xyz",
        org_id="org-1",
        transport=httpx.MockTransport(handler),
    )


def test_every_request_carries_the_bearer_api_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer cgk_test_xyz"
        return httpx.Response(200, json=[])

    with _client(handler) as client:
        client._request("GET", "/api/v1/orgs/org-1/documents")


def test_upload_document_posts_the_real_document_shape() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body == {"name": "paper.md", "raw_text": "Some text (10.1234/x)."}
        return httpx.Response(200, json={"id": "doc-1", "name": "paper.md"})

    with _client(handler) as client:
        document = client.upload_document("paper.md", "Some text (10.1234/x).")
    assert document["id"] == "doc-1"


def test_queue_run_posts_the_real_run_shape() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body == {"document_id": "doc-1"}
        return httpx.Response(200, json={"id": "run-1", "status": "queued"})

    with _client(handler) as client:
        run = client.queue_run("doc-1")
    assert run["status"] == "queued"


def test_queue_run_includes_a_pinned_version_when_given() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body == {"document_id": "doc-1", "document_version_id": "ver-2"}
        return httpx.Response(200, json={"id": "run-1", "status": "queued"})

    with _client(handler) as client:
        client.queue_run("doc-1", document_version_id="ver-2")


def test_wait_for_run_polls_until_a_terminal_status() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        status = "running" if calls["n"] < 3 else "completed"
        return httpx.Response(
            200,
            json={
                "id": "run-1",
                "status": status,
                "document_version_id": "ver-1",
                "citations": []
                if status != "completed"
                else [
                    {
                        "id": "cit-1",
                        "kind": "doi",
                        "raw_text": "10.1234/x",
                        "status": "valid",
                        "doi": "10.1234/x",
                        "url": None,
                        "resolved_title": "A Paper",
                        "claims": [
                            {
                                "id": "claim-1",
                                "citation_id": "cit-1",
                                "claim_text": "A claim.",
                                "status": "verified",
                                "evidence": [],
                                "judge_call": None,
                            }
                        ],
                    }
                ],
            },
        )

    with _client(handler) as client:
        run = client.wait_for_run("run-1", timeout_s=5.0, poll_s=0.01)
    assert calls["n"] == 3
    assert run.status == "completed"
    assert run.citations[0].claims[0].status == "verified"


def test_wait_for_run_raises_run_timeout_error_if_never_terminal() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"id": "run-1", "status": "running", "document_version_id": "v", "citations": []},
        )

    with _client(handler) as client, pytest.raises(RunTimeoutError):
        client.wait_for_run("run-1", timeout_s=0.05, poll_s=0.01)


def test_a_non_2xx_response_raises_citationguard_api_error_with_the_status_code() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="Organization not found")

    with _client(handler) as client, pytest.raises(CitationGuardApiError) as exc_info:
        client.get_run("missing-run")
    assert exc_info.value.status_code == 404
    assert "Organization not found" in exc_info.value.body


def test_verify_uploads_then_queues_then_waits() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "POST" and path.endswith("/documents"):
            calls.append("upload")
            return httpx.Response(200, json={"id": "doc-1", "name": "x"})
        if request.method == "POST" and path.endswith("/runs"):
            calls.append("queue")
            body = json.loads(request.content)
            assert body == {"document_id": "doc-1"}
            return httpx.Response(200, json={"id": "run-1", "status": "queued"})
        if "/runs/" in path:
            calls.append("poll")
            return httpx.Response(
                200,
                json={
                    "id": "run-1",
                    "status": "completed",
                    "document_version_id": "v",
                    "citations": [],
                },
            )
        raise AssertionError(f"unexpected request: {request.method} {path}")

    with _client(handler) as client:
        result = client.verify("Some text (10.1234/x).", name="x")
    assert calls == ["upload", "queue", "poll"]
    assert result.run.status == "completed"
    assert result.summary().startswith("run run-1 [completed]")


def test_verify_doi_wraps_the_doi_as_a_one_line_document() -> None:
    uploaded: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "POST" and path.endswith("/documents"):
            uploaded["body"] = json.loads(request.content)
            return httpx.Response(200, json={"id": "doc-1", "name": "x"})
        if request.method == "POST" and path.endswith("/runs"):
            return httpx.Response(200, json={"id": "run-1", "status": "queued"})
        return httpx.Response(
            200,
            json={
                "id": "run-1",
                "status": "completed",
                "document_version_id": "v",
                "citations": [],
            },
        )

    with _client(handler) as client:
        client.verify_doi("10.1234/x")
    body = uploaded["body"]
    assert isinstance(body, dict)
    assert body["raw_text"] == "10.1234/x"


def test_get_report_csv_returns_raw_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/report.csv")
        return httpx.Response(200, text="citation_kind,claim_status\ndoi,verified\n")

    with _client(handler) as client:
        csv_text = client.get_report_csv("run-1")
    assert "claim_status" in csv_text
