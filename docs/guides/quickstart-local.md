# Quickstart (local)

Run the whole system on a laptop with only Docker: Postgres, Redis, Floci (provisioned by
the same Terraform as production), a mock source-metadata service, a mock judge service,
the API, a worker and the dashboard. No AWS account and no provider keys are needed.

## Prerequisites

- Docker with Compose v2 (Docker Desktop or Docker Engine)
- `make`, `bash`, `openssl`
- For running tests outside containers: Python 3.12 with [uv](https://docs.astral.sh/uv/),
  Node 22 and pnpm 9

## Start

```bash
git clone https://github.com/euron-sde-team/euron-open-citationguard.git
cd euron-open-citationguard
make up      # builds images, applies Terraform against Floci, migrates, starts everything
make demo    # demo organization, documents and verification runs, prints logins
```

`make up` prints the URLs. `make demo` prints the dashboard login.

| Service | URL |
| --- | --- |
| Dashboard | http://localhost:5910 |
| API docs (Swagger) | http://localhost:5930/docs |
| Mock source-metadata service | http://localhost:5950 |
| Mock judge service | http://localhost:5951 |

Ports are overridable in `deploy/compose/.env` (`CG_WEB_PORT`, `CG_API_PORT`,
`CG_PG_PORT`, `CG_REDIS_PORT`, `CG_MOCK_SOURCE_PORT`, `CG_MOCK_AI_PORT`).

The first `make up` takes a few minutes while images build. Later starts reuse the state
volume.

## Your first verification

Sign in to the dashboard with the credentials `make demo` printed, or use the Python SDK
directly:

```python
from citationguard_sdk import CitationGuard

client = CitationGuard(api_url="http://localhost:5930", api_key="cgk_...", org_id="...")
result = client.verify(
    """
    Photosynthesis converts light energy into chemical energy (Smith, 2020,
    https://doi.org/10.1234/not-a-real-doi). This figure has been independently
    confirmed in follow-up work (https://example.com/definitely-not-a-real-page).
    """,
    name="first-document.md",
)
print(result.summary())
```

Or the CLI, which stores credentials after one sign-in:

```bash
pip install -e sdk/python   # or: pip install euron-citationguard (once published)
citationguard-cli init      # prompts for the server URL, email and password
citationguard-cli verify --file my-document.md
```

Either path produces a `VerificationRun` whose report lists every citation, every claim
attributed to it, its evidence, and its status. In the demo data a DOI that genuinely
resolves comes back `valid`; a fabricated DOI comes back `invalid` with every nearby claim
marked `invalid_citation` and zero judge calls made for it; a retracted citation comes back
`valid` but flagged `is_retracted`, a different and more specific finding.

## Watch the pipeline work

- **Citation Checker.** In the dashboard, open Checker and paste a single DOI or URL to
  verify it ad hoc, with no document upload needed, the same thing
  `citationguard-cli verify-doi --doi 10.1234/...` does from the command line.
- **Run detail.** Open any completed run to see each citation's resolution, each claim's
  evidence passage, and (for a judge-classified claim) the raw judge call, including the
  same-family warning when it fires.
- **Comparison.** Edit a demo document's text and re-verify it; open Runs and compare the
  new run against the previous one to see exactly what changed.
- **Reports.** Export any completed run as JSON or CSV from the Reports screen.

## Stop

```bash
make down    # stops containers and deletes their volumes
```

## Next

- [A full walkthrough](walkthrough.md)
- [Configuration reference](configuration.md)
- [Testing](testing.md)
- [Deploy to AWS](deploy-aws.md)
