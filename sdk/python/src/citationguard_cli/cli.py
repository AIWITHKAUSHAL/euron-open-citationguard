"""citationguard-cli: verify a document or a single DOI, and export a run's report,
against a running CitationGuard server. See docs/PLAN.md for the server side.
"""

from __future__ import annotations

import json
import sys

import click
import httpx

from citationguard_cli.config import (
    Credentials,
    clear_credentials,
    load_credentials,
    save_credentials,
)
from citationguard_sdk import CitationGuard, CitationGuardApiError, CitationGuardError


def _make_client(base_url: str, timeout: float) -> httpx.Client:
    """The only place `init` builds a raw httpx.Client (every other command goes
    through CitationGuard's own client): tests monkeypatch this to inject a mock
    transport with no real server process, the same seam this program's other CLIs
    use."""
    return httpx.Client(base_url=base_url, timeout=timeout)


def _require_credentials() -> Credentials:
    creds = load_credentials()
    if creds is None:
        click.echo("citationguard-cli: not signed in, run `citationguard-cli init` first", err=True)
        raise SystemExit(2)
    return creds


def _client(creds: Credentials) -> CitationGuard:
    return CitationGuard(api_url=creds.api_url, api_key=creds.api_key, org_id=creds.org_id)


@click.group()
@click.version_option(package_name="euron-citationguard")
def main() -> None:
    """Euron Open CitationGuard: check whether a document's citations are real and
    whether the sources they point to support the claims attributed to them."""


@main.command()
@click.option(
    "--api-url",
    prompt="CitationGuard server URL",
    default="http://localhost:5930",
    show_default=True,
)
@click.option("--email", prompt=True)
@click.option("--password", prompt=True, hide_input=True)
def init(api_url: str, email: str, password: str) -> None:
    """Sign in to a CitationGuard server and store an API key for later commands."""
    api_url = api_url.rstrip("/")
    try:
        with _make_client(api_url, 10.0) as http:
            resp = http.post("/api/v1/auth/login", json={"email": email, "password": password})
            if resp.status_code != 200:
                click.echo(f"citationguard-cli: sign-in failed ({resp.status_code})", err=True)
                raise SystemExit(1)
            session_token = resp.json()["session_token"]
            auth_header = {"authorization": f"Bearer {session_token}"}

            orgs = http.get("/api/v1/orgs", headers=auth_header).json()
            if not orgs:
                click.echo("citationguard-cli: this account belongs to no organization", err=True)
                raise SystemExit(1)
            org = orgs[0]
            if len(orgs) > 1:
                click.echo(f"Using organization {org['name']!r} (the first of {len(orgs)}).")

            # Org-scoped mutations only accept a cookie session plus the CSRF header, never
            # the dashboard's short-lived bearer session token (see
            # orgs.dependencies._actor_from_session): the cookie `http` already holds from
            # the login response above travels on this call automatically.
            created = http.post(
                f"/api/v1/orgs/{org['id']}/api-keys",
                json={"name": "citationguard-cli"},
                headers={"x-citationguard-csrf": "1"},
            )
            if created.status_code != 200:
                click.echo(
                    f"citationguard-cli: could not create an API key ({created.status_code}). "
                    "An admin or owner role is required.",
                    err=True,
                )
                raise SystemExit(1)
            api_key = created.json()["plaintext"]
    except httpx.HTTPError as exc:
        click.echo(f"citationguard-cli: could not reach {api_url}: {exc}", err=True)
        raise SystemExit(1) from exc

    save_credentials(Credentials(api_url=api_url, api_key=api_key, org_id=org["id"]))
    click.echo(f"Signed in to {api_url} as {email}, organization {org['name']!r}.")


@main.command()
def logout() -> None:
    """Remove the locally stored API key."""
    clear_credentials()
    click.echo("Credentials cleared.")


@main.command()
@click.option(
    "--file",
    "document_file",
    type=click.Path(exists=True, dir_okay=False),
    required=True,
    help="A plain text or Markdown file to verify.",
)
@click.option("--name", default=None, help="Defaults to the file name.")
@click.option("--timeout", "timeout_s", type=float, default=120.0, show_default=True)
def verify(document_file: str, name: str | None, timeout_s: float) -> None:
    """Upload a document and verify every citation and claim in it."""
    creds = _require_credentials()
    with open(document_file, encoding="utf-8") as f:
        raw_text = f.read()
    try:
        with _client(creds) as client:
            result = client.verify(raw_text, name=name or document_file, timeout_s=timeout_s)
    except CitationGuardError as exc:
        click.echo(f"citationguard-cli: {exc}", err=True)
        raise SystemExit(1) from exc
    click.echo(result.summary())


@main.command("verify-doi")
@click.option("--doi", required=True)
@click.option("--timeout", "timeout_s", type=float, default=120.0, show_default=True)
def verify_doi(doi: str, timeout_s: float) -> None:
    """Verify a single DOI ad hoc, the Citation Checker's command-line equivalent."""
    creds = _require_credentials()
    try:
        with _client(creds) as client:
            result = client.verify_doi(doi, timeout_s=timeout_s)
    except CitationGuardError as exc:
        click.echo(f"citationguard-cli: {exc}", err=True)
        raise SystemExit(1) from exc
    click.echo(result.summary())


@main.group("report")
def report_group() -> None:
    """Export a run's results."""


@report_group.command("export")
@click.option("--run-id", required=True)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["json", "csv"]),
    default="json",
    show_default=True,
)
def report_export(run_id: str, output_format: str) -> None:
    """Export one run's verification report."""
    creds = _require_credentials()
    try:
        with _client(creds) as client:
            if output_format == "csv":
                click.echo(client.get_report_csv(run_id))
                return
            report = client.get_report(run_id)
    except CitationGuardApiError as exc:
        click.echo(f"citationguard-cli: {exc}", err=True)
        raise SystemExit(1) from exc

    click.echo(
        json.dumps(
            {
                "run_id": report.run.id,
                "status": report.run.status,
                "composite_score": report.composite_score,
                "citations": [
                    {
                        "kind": c.kind,
                        "raw_text": c.raw_text,
                        "status": c.status,
                        "claims": [
                            {"claim_text": cl.claim_text, "status": cl.status} for cl in c.claims
                        ],
                    }
                    for c in report.run.citations
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
