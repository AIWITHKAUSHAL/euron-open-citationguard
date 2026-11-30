# Contributing

Thanks for helping improve Euron Open CitationGuard. This guide covers the workflow, the
bar a change has to clear, and the conventions the codebase follows.

## Ground rules

- **Open an issue first** for anything larger than a bug fix or a docs tweak, so we can
  agree on the approach before you invest time.
- **One concern per pull request.** A refactor and a feature are two PRs.
- **Security issues go through private reporting**, never a public issue. See
  [SECURITY.md](SECURITY.md).
- By contributing you agree your work is released under the [MIT License](LICENSE).

## Development setup

Requirements: Docker, Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 22 and
pnpm 9 (`corepack enable`), and `git`.

```bash
make up          # Postgres, Redis, Floci (provisioned by Terraform), mock source/judge, api, worker, web
make demo        # demo organization, documents and verification runs
make test        # unit tests (API and web)
```

[docs/guides/quickstart-local.md](docs/guides/quickstart-local.md) walks through the local
stack in detail.

## Before you open a pull request

Each of these must pass:

```bash
make lint typecheck test
make test-integration                  # the API against real Postgres and Redis
make e2e                               # when you touched a dashboard flow or infrastructure
make tf-validate tf-lint tf-security   # when you touched infra/terraform
make tf-aws-on-floci                   # same: apply and destroy aws-dev against Floci
make openapi                           # when you changed an endpoint (a test checks drift)
make sanitize                          # no credentials, account ids, resource ids or dashes
```

## Conventions

**Package by domain.** `apps/api/src/citationguard/<domain>/` owns its `router.py` (HTTP
only), `schemas.py` (the public contract), `service.py` (rules) and `models.py`.
Dependencies point inward: router, service, data. A domain calls another domain's
service, never its tables.

**Deterministic checks run before any judge call.** A citation that is malformed, a DOI
that does not resolve, or a source flagged retracted is decided without a model call.
A judge only classifies the claims deterministic checks could not settle on their own.

**A verdict is never a bare pass or fail.** Every claim is one of six explicit states
(verified, partially supported, unsupported, contradicted, invalid citation,
inconclusive). A composite score is always shown with its per-claim breakdown, never as
the only number a user sees.

**A judge call is auditable.** The retrieved evidence and the judge's raw response are
stored alongside the verdict. A judge from the same provider family as the document's own
authoring tooling is flagged, never silently accepted as neutral.

**Re-verifying a document creates a new run.** Past verification runs keep their own
citations, claims and evidence; re-running never overwrites a prior result, only adds a
new version to compare against.

**External sources sit behind a Protocol.** The Crossref client abstraction (so a mock
source service or a real provider is a file, not a switch edited in five places).

**Configuration is validated.** A new setting goes in `core/config.py`, is documented in
[docs/guides/configuration.md](docs/guides/configuration.md) in the same PR, and
security-relevant ones are enforced by `Settings.guard()` at boot.

**Database changes are new migrations.** Add an Alembic revision under
`apps/api/src/citationguard/migrations/versions/`. Never edit an applied one. Indexes for
every new filter the API exposes belong in the same revision.

**Comments explain why.** The code says what it does. Comments are for the constraint, the
incident, or the trade-off that made it this way.

**Style.** ruff and mypy `--strict` for Python; ESLint and TypeScript strict for the web.
No em dashes or en dashes anywhere (the sanitization check enforces it).

## Commit messages

Imperative mood with an optional scope: `sources: resolve a DOI through the Crossref
client`, `web: show the retraction flag next to a citation`. Explain the why in the body
when it is not obvious.

## Architecture decisions

Significant decisions are recorded in [docs/architecture/adr/](docs/architecture/adr/).
If your change reverses or extends one, add a new ADR rather than editing the old one.
