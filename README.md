<p align="center">
  <img src="docs/assets/banner.svg" alt="Euron Open CitationGuard: checks whether a document's citations are real and whether their sources support the claims attributed to them" width="100%">
</p>

<p align="center">
  <img alt="Open source" src="https://img.shields.io/badge/open_source-%E2%9D%A4-6d28d9?style=flat">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-7c3aed?style=flat"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776ab?style=flat&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-async-009688?style=flat&logo=fastapi&logoColor=white">
  <img alt="Next.js 15" src="https://img.shields.io/badge/Next.js-15-000000?style=flat&logo=nextdotjs&logoColor=white">
  <img alt="PostgreSQL 16" src="https://img.shields.io/badge/PostgreSQL-16-4169e1?style=flat&logo=postgresql&logoColor=white">
  <img alt="Redis 7" src="https://img.shields.io/badge/Redis-7-dc382d?style=flat&logo=redis&logoColor=white">
  <img alt="Terraform" src="https://img.shields.io/badge/IaC-Terraform-7b42bc?style=flat&logo=terraform&logoColor=white">
  <img alt="AWS" src="https://img.shields.io/badge/AWS-ready-ff9900?style=flat&logo=amazonwebservices&logoColor=white">
</p>

<p align="center">
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/stargazers"><img alt="Star this repo" src="https://img.shields.io/github/stars/euron-sde-team/euron-open-citationguard?style=social&label=Star%20this%20repo"></a>
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/fork"><img alt="Fork" src="https://img.shields.io/github/forks/euron-sde-team/euron-open-citationguard?style=social&label=Fork"></a>
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/watchers"><img alt="Watch" src="https://img.shields.io/github/watchers/euron-sde-team/euron-open-citationguard?style=social&label=Watch"></a>
  <br>
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/issues"><img alt="Open issues" src="https://img.shields.io/github/issues/euron-sde-team/euron-open-citationguard?style=flat&color=8b5cf6"></a>
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/pulls"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-34d399?style=flat"></a>
  <a href="https://github.com/euron-sde-team/euron-open-citationguard/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/euron-sde-team/euron-open-citationguard?style=flat&color=8b95a8"></a>
  <img alt="Runs locally with no AWS account" src="https://img.shields.io/badge/runs_locally-no_AWS_account_needed-1c0f33?style=flat">
  <br>
  <a href="#built-by-the-team-behind-euron"><img alt="Built by the team behind Euron" src="https://img.shields.io/badge/built_by-Euron-6d28d9?style=flat"></a>
</p>

<p align="center">
  <b><a href="#-quickstart">Quickstart</a></b> ·
  <b><a href="#️-architecture">Architecture</a></b> ·
  <b><a href="#-explore-the-repository">Explore the repo</a></b> ·
  <b><a href="docs/guides/walkthrough.md">Walkthrough</a></b> ·
  <b><a href="docs/api/openapi.yaml">API reference</a></b> ·
  <b><a href="#️-deploy-to-aws">Deploy</a></b> ·
  <b><a href="docs/architecture/security.md">Security</a></b> ·
  <b><a href="#-documentation">Docs</a></b>
</p>

**Euron Open CitationGuard** is an open-source, MIT-licensed, self-hosted citation and claim
verification platform, part of the open-source initiative of **ENGAGESPHERE TECHNOLOGY
PRIVATE LIMITED**. A citation existing is not the same as a citation being true. CitationGuard
checks both: every citation in a document is resolved against its real external source, every
factual claim attributed to a citation is checked against that source's actual content, and
the result is a report with the exact evidence behind every verdict, never a bare score.

- **Deterministic first.** A citation's existence, a URL's liveness, and a retraction flag are
  settled by direct lookups before any model call. A document whose citations are entirely
  fabricated completes verification with the judge call count at zero.
- **Evidence before judgment.** A claim is never classified from its own citation's text alone.
  The resolved source's real abstract and metadata are retrieved first, and the judge sees only
  the claim and that evidence.
- **Bias-aware judging.** The judge defaults to a model family different from whatever the
  document declares as its own generation source, with a visible warning when they match, the
  same structural mitigation this program's AgentEval project researched against self-preference
  bias.
- **Six explicit states, never a pass/fail.** Verified, partially supported, unsupported,
  contradicted, invalid citation, and inconclusive are never conflated with each other.
- **Fully auditable.** The retrieved evidence passage and the judge's raw request and response
  are stored with every claim and shown on the same screen as the verdict.

The whole stack runs on a laptop against an AWS emulator, and deploys to AWS from the same
Terraform.

<p align="center">
  <img src="docs/assets/tour.gif" alt="Product tour: sign in, overview, documents, document detail, citation checker, verification runs, run detail, run comparison, reports, audit log, settings and dark mode" width="100%">
</p>

> [!NOTE]
> Everything in the tour ran for real: Docker Compose on a laptop, with a mock source-metadata
> service and a mock judge service standing in for Crossref and a real model provider, both
> swappable for the real services by base URL alone. `make up && make demo` reproduces it.

<h3 align="center">Built by the team behind Euron</h3>

<p align="center">Euron Open CitationGuard comes from the people who build these platforms. If you like how this repository is built, come and see what we build with it.</p>

<p align="center">
  <a href="https://euron.one"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/euron-dark.svg"><img src="docs/assets/brand/euron-light.svg" alt="Euron: learn the latest technologies from industry experts. Visit euron.one" width="31%"></picture></a>
  <a href="https://euronsystems.com"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/euron-systems-dark.svg"><img src="docs/assets/brand/euron-systems-light.svg" alt="Euron Systems: the SaaS platform for educators and creators. Visit euronsystems.com" width="31%"></picture></a>
  <a href="https://alphaeuron.com"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/alpha-euron-dark.svg"><img src="docs/assets/brand/alpha-euron-light.svg" alt="Alpha Euron: where school kids grow creativity and tech skills with AI. Visit alphaeuron.com" width="31%"></picture></a>
</p>

<p align="center">
  <a href="https://www.instagram.com/euron_official"><img src="https://img.shields.io/badge/Instagram-E4405F?style=flat-square&logo=instagram&logoColor=white" alt="Instagram"></a>
  <a href="https://www.linkedin.com/company/euronone/posts/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"></a>
  <a href="https://x.com/euron712"><img src="https://img.shields.io/badge/X-000000?style=flat-square&logo=x&logoColor=white" alt="X"></a>
  <a href="https://www.youtube.com/@Euron-official"><img src="https://img.shields.io/badge/YouTube-FF0000?style=flat-square&logo=youtube&logoColor=white" alt="YouTube"></a>
  <a href="https://whatsapp.com/channel/0029VaeeJwq9RZAfPW9P2l07"><img src="https://img.shields.io/badge/WhatsApp_channel-25D366?style=flat-square&logo=whatsapp&logoColor=white" alt="WhatsApp channel"></a>
</p>

---

## 📚 Table of contents

- [Why CitationGuard](#-why-citationguard)
- [At a glance](#-at-a-glance)
- [Screenshots](#️-screenshots)
- [Features](#-features)
- [Architecture](#️-architecture)
  - [The verification pipeline](#the-verification-pipeline)
- [Tech stack](#-tech-stack)
- [Prerequisites](#-prerequisites)
- [Quickstart](#-quickstart)
- [Explore the repository](#-explore-the-repository)
- [API](#-api)
- [Configuration](#️-configuration)
- [Deploy to AWS](#️-deploy-to-aws)
- [Security model](#-security-model)
- [Testing](#-testing)
- [Documentation](#-documentation)
- [Roadmap](#️-roadmap)
- [FAQ](#-faq)
- [Contributing, security and license](#-contributing-security-and-license)

## 💡 Why CitationGuard

A document can cite a source that does not exist, cite a real source that says something
different from what is claimed, or quote a source retracted years ago. The citation existing
proves nothing on its own; a reader would have to open every reference and check it by hand,
which does not scale and rarely happens.

Comparable products, confirmed by research rather than assumed: **Ragas**, **DeepEval** and
**TruLens** all ship a faithfulness or groundedness metric, but all three check whether a
generated answer is consistent with context a RAG system already retrieved and controls, never
whether an independent external source the document itself cites actually exists and actually
supports the claim attributed to it. The closest things to CitationGuard's own problem are
narrow, recent academic tools with no general-purpose self-hosted platform, and a commercial
citation verifier that is not open source and not self-hostable.

CitationGuard's angle: verify the citation against its own real external source, not against
the system's own retrieved context, self-hosted and MIT licensed, with every verdict traceable
to the exact evidence passage that produced it.

## 📊 At a glance

| | |
| --- | --- |
| **Surface** | Dashboard (Next.js), admin API (`/api/v1`), Python SDK, CLI (`citationguard-cli`) |
| **Verification** | Citation Validator (DOI/URL resolution, retraction flagging), Claim Evidence Checker (six-state classification), Document Verification Report (JSON/CSV export) |
| **Claim states** | verified, partially supported, unsupported, contradicted, invalid citation, inconclusive |
| **Judge bias mitigation** | Cross-family judge by default, visible same-family warning when it matches the document's own declared source |
| **Infrastructure** | 7 Terraform modules, 3 environments (local emulator, AWS dev, AWS prod); the full AWS stack applied end to end against Floci |
| **Tests** | 80 API unit, 11 integration, 18 SDK unit, 64 web (Vitest), 18 browser end to end, a 40-combination browser QA sweep |
| **License** | MIT |

## 🖼️ Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/01-overview.png" alt="Overview"><br><sub><b>Overview.</b> Verdict distribution across all six claim states, never collapsed into one number.</sub></td>
    <td width="50%"><img src="docs/assets/screenshots/02-documents.png" alt="Documents"><br><sub><b>Documents.</b> Upload and track documents, with every version and run.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/assets/screenshots/03-document-detail.png" alt="Document detail"><br><sub><b>Document detail.</b> Versions and the verification runs against each one.</sub></td>
    <td><img src="docs/assets/screenshots/04-citation-checker.png" alt="Citation Checker"><br><sub><b>Citation Checker.</b> Verify a single DOI or URL ad hoc, with no document upload.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/assets/screenshots/05-verification-runs.png" alt="Verification runs"><br><sub><b>Verification runs.</b> Every run's history, status and completion time.</sub></td>
    <td><img src="docs/assets/screenshots/06-run-detail.png" alt="Run detail"><br><sub><b>Run detail.</b> Every citation, its claims, the retrieved evidence, and the raw judge call.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/assets/screenshots/07-run-comparison.png" alt="Run comparison"><br><sub><b>Run comparison.</b> Diff two runs of the same document after a re-verification.</sub></td>
    <td><img src="docs/assets/screenshots/08-reports.png" alt="Reports"><br><sub><b>Reports.</b> Export a completed run as JSON or CSV.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/assets/screenshots/09-audit-log.png" alt="Audit log"><br><sub><b>Audit log.</b> Every run, judge-response reveal, and membership change, with the acting user.</sub></td>
    <td><img src="docs/assets/screenshots/10-settings.png" alt="Settings"><br><sub><b>Settings.</b> Members, roles and API keys.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/assets/screenshots/00-sign-in.png" alt="Sign in"><br><sub><b>Sign in.</b> Organizations with owner, admin, member and viewer roles.</sub></td>
    <td><img src="docs/assets/screenshots/11-dark-mode.png" alt="Dark mode"><br><sub><b>Dark mode.</b> Every screen, in both themes.</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><img src="docs/assets/screenshots/12-mobile.png" alt="Phone" width="32%"><br><sub><b>Phone.</b> Responsive down to phone width.</sub></td>
  </tr>
</table>

## ✨ Features

<table>
<tr>
<td valign="top" width="50%">

#### 🔗 Citation Validator
- **Extraction**: DOI pattern, bare URL, and simple structured reference-list lines.
- **DOI resolution** through the real Crossref API (polite pool, mockable by base URL for
  CI, tests and the demo), checking title, author and year against what the citation claims.
- **URL liveness and redirect checking.**
- **Retraction flagging** from Crossref's own `update-type: retraction` field, distinct from
  an invalid citation.

</td>
<td valign="top" width="50%">

#### 🧪 Claim Evidence Checker
- **Deterministic first**: a citation's existence settles with zero model calls before any
  claim is judged.
- **Evidence retrieved before judgment**: the resolved source's real abstract and metadata,
  never the citation's own text alone.
- **Six-state classification**, with a judge model used only for what cannot already be
  settled deterministically.
- **Cross-family judge by default**, with a visible same-family warning.

</td>
</tr>
<tr>
<td valign="top">

#### 📄 Document Verification Report
- **Every claim, its citation, and its evidence**, exportable as JSON or CSV.
- **A composite score is opt-in**, always shown with the per-claim breakdown, never alone.
- **Versioned re-verification**: editing and re-running a document creates a new run version;
  past runs are never overwritten.
- **Run comparison** between any two runs of the same document.

</td>
<td valign="top">

#### 🏢 Multi-tenant and auditable
- **`organization_id` on every tenant table**, structural isolation in the repository layer.
- **Roles**: owner, admin, member, viewer.
- **Append-only audit log** for every run, judge-response reveal, and membership change.
- **Python SDK and CLI** (`citationguard-cli init/verify/verify-doi/report export`).

</td>
</tr>
</table>

## 🏗️ Architecture

<p align="center">
  <img src="docs/assets/diagrams/architecture.svg" alt="Architecture: dashboard and SDK clients call the api, which uses Postgres and Redis; the worker claims queued runs and calls a Crossref-shaped source service and a judge service, or their mocks" width="100%">
</p>

One Python package (`citationguard`) serves the admin API (`/api/v1`) and the worker; the
worker claims queued `VerificationRun` rows (`FOR UPDATE SKIP LOCKED`) and drives them through
the pipeline below. The Next.js dashboard proxies to the admin API; the Python SDK and CLI call
it directly over HTTP.

### The verification pipeline

<p align="center">
  <img src="docs/assets/diagrams/six-state-classification.svg" alt="Data flow: a citation is resolved deterministically first; an unresolved citation's claims are invalid_citation with zero judge calls; a resolved citation's evidence is retrieved and a judge classifies the claim into one of five remaining states" width="100%">
</p>

1. **Extract citations** (DOI pattern, bare URL, a structured reference-list line).
2. **Resolve deterministically**: DOI through Crossref (or the mock), URL by HTTP liveness.
   An unresolved citation needs no further step; its claims are `invalid_citation` with zero
   judge calls.
3. **Retrieve evidence** for every resolved citation: the real abstract and metadata.
4. **Classify each claim** into verified, partially supported, unsupported, contradicted or
   inconclusive, judged against the retrieved evidence, never the citation's own text.
5. **Store and report**: citations, claims, evidence and the raw judge call are all written
   before a run is marked completed, all auditable from the same screen as the verdict.

Full detail: [HLD](docs/architecture/HLD.md), [LLD](docs/architecture/LLD.md),
[verification methodology](docs/architecture/verification-methodology.md).

## 🧰 Tech stack

| Layer | Technology |
| --- | --- |
| API, worker | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg), Alembic, httpx |
| Dashboard | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, shadcn components, TanStack Query |
| SDK and CLI | Python, httpx, Click |
| Data | PostgreSQL 16, Redis 7 |
| AWS | ECS Fargate, ALB, RDS, ElastiCache, Secrets Manager, ECR, CloudWatch |
| Local | Docker Compose, Floci (AWS emulator), a mock source-metadata service, a mock judge service |
| Quality | pytest, Vitest, Playwright, Puppeteer, ruff, mypy `--strict`, ESLint, tflint, checkov, gitleaks |

## 📋 Prerequisites

- Docker with Compose v2
- `make`, `bash`, `openssl`
- For development outside containers: Python 3.12 with [uv](https://docs.astral.sh/uv/),
  Node 22 and pnpm 9

## 🚀 Quickstart

```bash
git clone https://github.com/euron-sde-team/euron-open-citationguard.git
cd euron-open-citationguard
make up      # Postgres, Redis, Floci (provisioned by Terraform), mock services, api, worker, web
make demo    # demo organization, a document with a genuine mix of verdicts; prints the login
```

Open the dashboard at http://localhost:5910 and sign in with the printed credentials. Or
verify a document with the Python SDK:

```python
from citationguard_sdk import CitationGuard

client = CitationGuard(api_url="http://localhost:5930", api_key="cgk_...", org_id="...")
result = client.verify("A claim near a citation (10.1234/example).", name="example.md")
print(result.summary())
```

[The quickstart guide](docs/guides/quickstart-local.md) walks through the Citation Checker, a
retracted citation and a fabricated one. [The full walkthrough](docs/guides/walkthrough.md)
follows the demo document claim by claim. `make down` removes everything.

## 🧭 Explore the repository

```text
euron-open-citationguard/
├── apps/
│   ├── api/                  Python package: admin API, worker, mock services
│   │   └── src/citationguard/
│   │       ├── citations/        extraction, resolution; Citation/Claim/Evidence/JudgeCall models
│   │       ├── sources/          the Crossref client, source_cache
│   │       ├── claims/            claim extraction, evidence retrieval orchestration
│   │       ├── verifiers/         the judge Protocol, the rubric, same-family detection
│   │       ├── runs/              verification run orchestration
│   │       ├── documents/ orgs/ users/ api_keys/ auth/ reports/ audit/ system/
│   │       ├── core/              config, db, redis, errors, security, logging
│   │       ├── migrations/        Alembic revisions
│   │       └── worker.py          the verification worker
│   └── web/                  Next.js dashboard (features/<domain>, components, lib)
├── sdk/python/                Python SDK and the citationguard-cli console script
├── infra/
│   ├── terraform/            modules + envs (local-floci, aws-dev, aws-prod)
│   └── docker/                api and web images
├── deploy/compose/            the local stack
├── e2e/                       Playwright browser tests
├── scripts/                   QA sweep and screenshots, sanitization check
└── docs/                      architecture, ADRs, guides, OpenAPI
```

## 🔌 API

Every endpoint lives under `/api/v1`, documented in
[docs/api/openapi.yaml](docs/api/openapi.yaml) and served interactively at `/docs`. The error
envelope is consistent everywhere: `{"error": {"code", "type", "message", "details"}}`.

| Area | Endpoints |
| --- | --- |
| Auth | login, logout, current user, password change |
| Organizations | create, list, members, API keys, audit log |
| Documents | upload, list, detail, versions |
| Verification runs | queue, list, detail, report (JSON and CSV) |
| System | `/healthz`, `/readyz`, `/metrics` |

The Python SDK (`sdk/python`) and `citationguard-cli` wrap this surface; see
[LLD.md](docs/architecture/LLD.md#the-python-sdk-and-cli).

## ⚙️ Configuration

All settings are environment variables, validated at boot; production refuses to start with
development secrets. The most important:

| Variable | Default | |
| --- | --- | --- |
| `SESSION_SECRET` | development value | Signs dashboard session tokens; 32+ random characters in production |
| `API_KEY_PEPPER` | development value | HMAC pepper for API key hashes; changing it invalidates every key |
| `MOCK_SOURCE_URL` | unset | Points citation resolution at the mock Crossref-shaped service instead of the real API |
| `MOCK_AI_URL` | unset | Points claim classification at the mock judge service instead of a real provider |
| `SOURCE_CONTACT_EMAIL` | `citationguard@example.com` | Sent with every real Crossref request per its polite-pool convention |

The full list is in the [configuration reference](docs/guides/configuration.md).

## ☁️ Deploy to AWS

```bash
cd infra/terraform/envs/aws-dev        # or aws-prod
cp terraform.tfvars.example terraform.tfvars
terraform init && terraform apply -target=module.ecr
# build and push the api and web images, then:
terraform apply
```

This creates a VPC, RDS PostgreSQL, ElastiCache Redis, a Secrets Manager entry sealing
`DATABASE_URL` and `REDIS_URL`, ECR, ECS Fargate services behind an ALB, and CloudWatch alarms.
There is no KMS or storage module: CitationGuard has no per-record secret to seal and no
object storage dependency of its own
([ADR-0001](docs/architecture/adr/0001-no-aws-dependency-beyond-postgres-redis.md)). The
maintainers develop against the local emulator; every environment passes `terraform validate`,
tflint and checkov, and the full `aws-dev` stack is applied and destroyed against Floci
(`make tf-aws-on-floci`) on every infrastructure change. Step by step:
[deploy guide](docs/guides/deploy-aws.md).

## 🔐 Security model

| Area | How |
| --- | --- |
| Dashboard sessions | argon2id password hashing, httpOnly cookie, per-account lockout and per-IP throttling, sessions die on password change |
| API keys | Peppered HMAC-SHA256, scoped to one organization and one role, revocation takes effect immediately |
| CSRF | Required custom header on every cookie-authenticated mutation, which a cross-origin page cannot attach without a CORS preflight the origin allowlist refuses |
| Tenant isolation | Every repository call filters by the caller's organization id; a mismatch returns 404, never 403 |
| Judge calls | Only the rendered rubric prompt reaches the judge, no document fields or tool access, so a prompt-injection attempt has nothing beyond that one response to act on |
| Secrets | `DATABASE_URL`/`REDIS_URL` sealed in Secrets Manager, injected as ECS task secrets, never a plain environment variable |
| Infrastructure | Private subnets, TLS at the edge, least-privilege task roles, checkov clean |

Report vulnerabilities privately: see [SECURITY.md](SECURITY.md). Details:
[security](docs/architecture/security.md), [threat model](docs/architecture/threat-model.md).

## 🧪 Testing

| Suite | What it proves | Run |
| --- | --- | --- |
| Unit, API (80) | Security primitives, citation extraction and resolution, claim extraction and classification, judge rubric parsing and same-family detection, config guards, report shaping, role checks | `make test` |
| Unit, web (64) | Vitest: formatting, error envelope shaping, status and claim-state labels, role checks, claim matching, the typed API client | `make test` |
| Unit, SDK (18) | The Python SDK and `citationguard-cli` against a mocked transport, no running server | `uv run pytest tests/unit` in `sdk/python` |
| Integration (11) | The real API against Postgres, Redis and the mock source/judge services over HTTP, one test per acceptance criterion in `docs/PLAN.md` | `make test-integration` |
| Browser (18) | Sign-in, document upload and verification, the Citation Checker, run comparison, reports, audit log, settings | `make e2e` |
| Browser QA (40/40) | Every dashboard page in light and dark at desktop and phone width: no console errors, failed requests, broken images or overflow | `make qa` |
| Infrastructure | `terraform validate` (3 environments), tflint, checkov, sanitization (secrets, account ids, em and en dashes) | `make tf-validate tf-lint tf-security sanitize` |
| AWS on Floci | The full `aws-dev` environment plans, applies, re-plans with no diff, and destroys against a throwaway Floci | `make tf-aws-on-floci` |

[Testing guide](docs/guides/testing.md)

## 📖 Documentation

| Architecture | Guides |
| --- | --- |
| [High-level design](docs/architecture/HLD.md) | [Quickstart (local)](docs/guides/quickstart-local.md) |
| [Low-level design](docs/architecture/LLD.md) | [Configuration reference](docs/guides/configuration.md) |
| [Data model](docs/architecture/data-model.md) | [Testing](docs/guides/testing.md) |
| [Verification methodology](docs/architecture/verification-methodology.md) | [Deploy to AWS](docs/guides/deploy-aws.md) |
| [Security](docs/architecture/security.md) | [Local against real AWS](docs/guides/local-with-aws.md) |
| [Threat model](docs/architecture/threat-model.md) | [Operations runbook](docs/guides/operations.md) |
| [Decision records](docs/architecture/adr/) | [Troubleshooting](docs/guides/troubleshooting.md) |
| [API reference (OpenAPI)](docs/api/openapi.yaml) | [Walkthrough](docs/guides/walkthrough.md) |

## 🗺️ Roadmap

0.1.0 ships the brief's own closing recommendation: the Citation Validator, the Claim Evidence
Checker, and the Document Verification Report. Honestly stated limitations at this version:

- No custom citation-style parsing beyond DOI, URL and a simple reference line (APA, MLA,
  Chicago, IEEE, Harvard, Vancouver and BibTeX/RIS/CSL import and export are roadmap).
- The Citation Checker is implemented through the same verification pipeline as a document
  upload (a reusable ad hoc path) rather than a dedicated, separately specified endpoint.
- No organization-wide stats aggregation endpoint beyond what the Overview screen's own
  queries compute on demand.
- No per-document-runs filter endpoint (runs are listed per organization; filtering to one
  document's runs happens in the document detail screen's own query, not a dedicated filter
  parameter on the runs list endpoint).
- PDF and DOCX ingestion, additional academic metadata providers (OpenAlex, Semantic Scholar,
  PubMed, arXiv, Unpaywall), quote verification, a TypeScript SDK, LangChain/LangGraph
  adapters, pluggable Ragas/DeepEval backend verifiers, and SSO/OIDC.

Have an idea? [Open a feature request](https://github.com/euron-sde-team/euron-open-citationguard/issues/new/choose).

## ❓ FAQ

<details>
<summary><b>Does a citation existing mean it is trustworthy?</b></summary>

No, and that is the whole point. CitationGuard resolves the citation against its real external
source and checks whether that source actually supports the specific claim attributed to it,
distinct findings reported separately, never collapsed into one score.
</details>

<details>
<summary><b>Why does the judge never see the rest of the document?</b></summary>

So a prompt-injection attempt hidden inside a claim's own text has nothing beyond that one
classification call's response to act on. The judge Protocol only ever receives the rendered
rubric prompt: the claim text and its evidence passage, nothing else.
</details>

<details>
<summary><b>How is judge self-preference bias handled?</b></summary>

The judge defaults to a different provider family than whatever the document declares as its
own generation source. When they match anyway, every affected verdict carries a visible
`same_family_warning`, never silently treated as neutral.
</details>

<details>
<summary><b>What happens to claims near a citation that does not resolve?</b></summary>

They are classified `invalid_citation` directly, with zero judge calls: there is no evidence
to retrieve or judge for a source that does not exist.
</details>

<details>
<summary><b>Is a retracted citation the same as an invalid one?</b></summary>

No. A retracted citation is real and was genuinely published; `is_retracted` is a distinct,
more specific finding than `invalid`, and the two are never merged.
</details>

<details>
<summary><b>Does re-verifying a document lose the previous result?</b></summary>

No. Editing a document creates a new version; starting a new run creates a new
`VerificationRun`. Past runs are never overwritten, and the dashboard can compare any two.
</details>

<details>
<summary><b>Do I need an AWS account or provider API keys to try it?</b></summary>

No. `make up` runs everything on Docker, with a mock source-metadata service and a mock judge
service standing in for Crossref and a real model provider, both swappable by base URL alone.
</details>

## 🤝 Contributing, security and license

Contributions are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[code of conduct](CODE_OF_CONDUCT.md). Report security issues privately as described in
[SECURITY.md](SECURITY.md).

Released under the [MIT License](LICENSE). Copyright (c) 2026 ENGAGESPHERE TECHNOLOGY
PRIVATE LIMITED and the Euron Open CitationGuard contributors.

<p align="center">
  If CitationGuard helps you trust a document's citations, <b><a href="https://github.com/euron-sde-team/euron-open-citationguard/stargazers">⭐ star the repository</a></b>.
</p>
