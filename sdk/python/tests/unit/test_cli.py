"""CliRunner-driven tests of citationguard-cli's entry point. ``init``/``logout`` are
tested against an httpx.MockTransport standing in for the real API (the same seam this
program's other CLIs' own test_cli.py uses); the other commands are tested by
monkeypatching CitationGuard's client methods directly, since their job is thin argument
plumbing onto a client already covered by test_client.py, not request/response shapes of
their own.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest
from click.testing import CliRunner

from citationguard_cli import cli as cli_module
from citationguard_cli.cli import main
from citationguard_cli.config import Credentials, config_dir, save_credentials
from citationguard_sdk.client import VerifyResult
from citationguard_sdk.models import VerificationReport, run_from_json


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture(autouse=True)
def _isolated_config_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))


def _mock_client_factory(
    handler: Callable[[httpx.Request], httpx.Response],
) -> Callable[[str, float], httpx.Client]:
    def factory(base_url: str, timeout: float) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(handler), base_url=base_url)

    return factory


def test_init_saves_credentials_on_success(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/auth/login":
            return httpx.Response(200, json={"session_token": "sess-abc"})
        if request.url.path == "/api/v1/orgs":
            assert request.headers["authorization"] == "Bearer sess-abc"
            return httpx.Response(200, json=[{"id": "org-1", "name": "Acme"}])
        if request.url.path == "/api/v1/orgs/org-1/api-keys":
            # The server's org-scoped mutations require the CSRF header on a cookie session.
            if request.headers.get("x-citationguard-csrf") != "1":
                return httpx.Response(403, json={"error": {"code": "csrf_required"}})
            return httpx.Response(200, json={"plaintext": "cgk_test_xyz"})
        raise AssertionError(f"unexpected request to {request.url.path}")

    monkeypatch.setattr(cli_module, "_make_client", _mock_client_factory(handler))

    result = runner.invoke(
        main,
        [
            "init",
            "--api-url",
            "http://fake-citationguard",
            "--email",
            "owner@example.test",
            "--password",
            "whatever",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Acme" in result.output
    saved = json.loads((config_dir() / "credentials.json").read_text())
    assert saved == {
        "api_url": "http://fake-citationguard",
        "api_key": "cgk_test_xyz",
        "org_id": "org-1",
    }


def test_init_with_bad_credentials_fails_cleanly(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "nope"})

    monkeypatch.setattr(cli_module, "_make_client", _mock_client_factory(handler))

    result = runner.invoke(
        main,
        [
            "init",
            "--api-url",
            "http://fake-citationguard",
            "--email",
            "x@example.test",
            "--password",
            "x",
        ],
    )

    assert result.exit_code == 1
    assert "sign-in failed" in result.output
    assert not (config_dir() / "credentials.json").is_file()


def test_logout_clears_saved_credentials(runner: CliRunner) -> None:
    save_credentials(Credentials(api_url="http://x", api_key="cgk_x", org_id="o"))
    assert (config_dir() / "credentials.json").is_file()

    result = runner.invoke(main, ["logout"])

    assert result.exit_code == 0
    assert not (config_dir() / "credentials.json").is_file()


def test_verify_without_being_signed_in_exits_two(runner: CliRunner, tmp_path: Path) -> None:
    doc = tmp_path / "paper.md"
    doc.write_text("A claim (10.1234/x).")
    result = runner.invoke(main, ["verify", "--file", str(doc)])
    assert result.exit_code == 2
    assert "not signed in" in result.output


def test_verify_calls_the_client_with_the_files_contents(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    save_credentials(Credentials(api_url="http://x", api_key="cgk_x", org_id="org-1"))
    doc = tmp_path / "paper.md"
    doc.write_text("A claim (10.1234/x).")

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = False
    run = run_from_json(
        {"id": "run-1", "status": "completed", "document_version_id": "v", "citations": []}
    )
    mock_client.verify.return_value = VerifyResult(run=run)
    monkeypatch.setattr(cli_module, "_client", lambda creds: mock_client)

    result = runner.invoke(main, ["verify", "--file", str(doc)])

    assert result.exit_code == 0, result.output
    assert "run-1" in result.output
    mock_client.verify.assert_called_once()
    args, _kwargs = mock_client.verify.call_args
    assert args[0] == "A claim (10.1234/x)."


def test_verify_doi_calls_the_client_with_the_given_doi(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_credentials(Credentials(api_url="http://x", api_key="cgk_x", org_id="org-1"))
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = False
    run = run_from_json(
        {"id": "run-1", "status": "completed", "document_version_id": "v", "citations": []}
    )
    mock_client.verify_doi.return_value = VerifyResult(run=run)
    monkeypatch.setattr(cli_module, "_client", lambda creds: mock_client)

    result = runner.invoke(main, ["verify-doi", "--doi", "10.1234/x"])

    assert result.exit_code == 0, result.output
    mock_client.verify_doi.assert_called_once_with("10.1234/x", timeout_s=120.0)


def test_report_export_json_prints_the_composite_score_and_citations(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_credentials(Credentials(api_url="http://x", api_key="cgk_x", org_id="org-1"))
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = False
    run = run_from_json(
        {
            "id": "run-1",
            "status": "completed",
            "document_version_id": "v",
            "citations": [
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
        }
    )
    mock_client.get_report.return_value = VerificationReport(run=run, composite_score=1.0)
    monkeypatch.setattr(cli_module, "_client", lambda creds: mock_client)

    result = runner.invoke(main, ["report", "export", "--run-id", "run-1"])

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["run_id"] == "run-1"
    assert data["composite_score"] == 1.0
    assert data["citations"][0]["claims"][0]["status"] == "verified"


def test_report_export_csv_prints_the_raw_csv(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_credentials(Credentials(api_url="http://x", api_key="cgk_x", org_id="org-1"))
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = False
    mock_client.get_report_csv.return_value = "citation_kind,claim_status\ndoi,verified\n"
    monkeypatch.setattr(cli_module, "_client", lambda creds: mock_client)

    result = runner.invoke(main, ["report", "export", "--run-id", "run-1", "--format", "csv"])

    assert result.exit_code == 0, result.output
    assert "claim_status" in result.output
