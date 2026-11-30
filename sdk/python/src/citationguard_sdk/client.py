"""The CitationGuard client: upload a document, queue and wait for a verification run,
and read its report, against a real running CitationGuard server. Every method calls a
real endpoint the dashboard and the worker themselves use (see apps/api's documents/,
runs/ and reports/ routers); this client never reimplements extraction, resolution or
classification, the server always runs the real verification.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Self

import httpx

from citationguard_sdk.errors import CitationGuardApiError, RunTimeoutError
from citationguard_sdk.models import (
    VerificationReport,
    VerificationRun,
    report_from_json,
    run_from_json,
)

_TERMINAL_STATUSES = frozenset({"completed", "failed"})


@dataclass(frozen=True, slots=True)
class VerifyResult:
    run: VerificationRun

    def summary(self) -> str:
        counts: dict[str, int] = {}
        for citation in self.run.citations:
            for claim in citation.claims:
                counts[claim.status] = counts.get(claim.status, 0) + 1
        breakdown = ", ".join(f"{status}={count}" for status, count in sorted(counts.items()))
        return f"run {self.run.id} [{self.run.status}]: {breakdown or 'no claims'}"


class CitationGuard:
    def __init__(
        self,
        api_url: str,
        api_key: str,
        org_id: str,
        *,
        timeout_s: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """``transport`` is for tests only: httpx's own MockTransport or ASGITransport,
        so a unit test can verify this client's request shapes against a fake or an
        in-process real app with no real server process and no network socket, the
        same seam apps/api's own tests use against mocksource/mockai."""
        self._org_id = org_id
        self._http = httpx.Client(
            base_url=api_url.rstrip("/"),
            headers={"authorization": f"Bearer {api_key}"},
            timeout=timeout_s,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- low level -------------------------------------------------------------------

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        resp = self._http.request(method, path, **kwargs)
        if resp.status_code >= 400:
            raise CitationGuardApiError(resp.status_code, resp.text)
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    # -- documents ---------------------------------------------------------------------

    def upload_document(self, name: str, raw_text: str) -> dict[str, Any]:
        return self._request(  # type: ignore[no-any-return]
            "POST",
            f"/api/v1/orgs/{self._org_id}/documents",
            json={"name": name, "raw_text": raw_text},
        )

    def get_document(self, document_id: str) -> dict[str, Any]:
        return self._request(  # type: ignore[no-any-return]
            "GET", f"/api/v1/orgs/{self._org_id}/documents/{document_id}"
        )

    # -- runs --------------------------------------------------------------------------

    def queue_run(
        self, document_id: str, *, document_version_id: str | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"document_id": document_id}
        if document_version_id is not None:
            payload["document_version_id"] = document_version_id
        return self._request(  # type: ignore[no-any-return]
            "POST", f"/api/v1/orgs/{self._org_id}/runs", json=payload
        )

    def get_run(self, run_id: str) -> VerificationRun:
        return run_from_json(self._request("GET", f"/api/v1/orgs/{self._org_id}/runs/{run_id}"))

    def wait_for_run(
        self, run_id: str, *, timeout_s: float = 120.0, poll_s: float = 1.0
    ) -> VerificationRun:
        """Polls GET .../runs/{run_id} until it reaches a terminal status. A run only
        progresses once a worker process claims it (see apps/api's worker.py); this SDK
        never claims or runs anything itself."""
        deadline = time.monotonic() + timeout_s
        while True:
            run = self.get_run(run_id)
            if run.status in _TERMINAL_STATUSES:
                return run
            if time.monotonic() >= deadline:
                raise RunTimeoutError(run_id, timeout_s)
            time.sleep(poll_s)

    # -- reports -------------------------------------------------------------------------

    def get_report(self, run_id: str) -> VerificationReport:
        return report_from_json(
            self._request("GET", f"/api/v1/orgs/{self._org_id}/runs/{run_id}/report")
        )

    def get_report_csv(self, run_id: str) -> str:
        resp = self._http.get(f"/api/v1/orgs/{self._org_id}/runs/{run_id}/report.csv")
        if resp.status_code >= 400:
            raise CitationGuardApiError(resp.status_code, resp.text)
        return resp.text

    # -- the brief's proposed shape ----------------------------------------------------

    def verify(
        self,
        document: str,
        *,
        name: str = "document",
        checks: list[str] | None = None,
        timeout_s: float = 120.0,
    ) -> VerifyResult:
        """``guard.verify(document=..., checks=[...])``, the shape docs/PLAN.md's SDK
        section specifies. ``document`` is the raw text to verify. ``checks`` is accepted
        for forward compatibility with a future per-check selection (docs/PLAN.md's
        roadmap); 0.1.0 always runs every check a verification run performs, so passing
        it has no effect yet, and this is stated here rather than silently ignored
        without comment."""
        del checks
        uploaded = self.upload_document(name, document)
        run = self.queue_run(uploaded["id"])
        result = self.wait_for_run(run["id"], timeout_s=timeout_s)
        return VerifyResult(run=result)

    def verify_doi(self, doi: str, *, timeout_s: float = 120.0) -> VerifyResult:
        """Verify a single DOI ad hoc (docs/PLAN.md's Citation Checker), by wrapping it
        in a one-line document: the same extraction and resolution path a full document
        upload uses, applied to the smallest possible document."""
        return self.verify(doi, name=f"ad-hoc check: {doi}", timeout_s=timeout_s)
