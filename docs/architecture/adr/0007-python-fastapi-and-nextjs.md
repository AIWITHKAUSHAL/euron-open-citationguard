# ADR-0007: Python and FastAPI for the API, Next.js for the dashboard

- **Status:** Accepted
- **Date:** 2026-11-12

## Context

This program's stack is fixed across every project (top-level CLAUDE.md section 2):
Python 3.12 with FastAPI for the backend, Next.js 15 with React 19 for the frontend,
regardless of the individual project's domain. CitationGuard's own brief proposed plain
React for the dashboard, which this program's standing rule overrides, matching every
sibling project (TokenShield, HRMS, SecretGuard, AgentEval) rather than introducing a
one-off frontend stack for this project alone.

## Decision

The API ships as one Python package, `citationguard` (FastAPI, Pydantic v2, SQLAlchemy 2
async, Alembic, uv), with process roles `citationguard serve|worker|migrate|seed-demo`
sharing one codebase so a verification run executed by the worker and a verification run
exercised by a unit test apply byte-identical citation-parsing and classification logic.
The dashboard is a Next.js 15 App Router application (shadcn components, TanStack Query,
Tailwind v4), proxying to the admin API rather than embedding any business logic of its
own. The Python SDK (`sdk/python`) imports the same shared library the API and worker use
for citation extraction and the Crossref client, so a verification run triggered by the SDK
locally and one executed by the worker in production apply the same logic, not a
reimplementation.

## Consequences

**Good**
- Consistency with every other project in this program: a contributor who has worked on
  one Euron Open project recognizes this one's layout immediately.
- FastAPI's automatic OpenAPI generation keeps `docs/api/openapi.yaml` and the generated
  TypeScript client drift-tested against the live app, rather than hand-maintained.
- Async SQLAlchemy and asyncpg handle the concurrent verification runs a multi-tenant
  deployment needs without a separate async framework migration later.

**Bad / caveats**
- The brief's own proposed stack (plain React, implicitly Node-only) is not what ships;
  this is a deliberate, documented deviation, not an oversight, consistent with this
  program's other stack overrides (for example, every project is MIT-licensed regardless
  of what its own brief proposed).

## Alternatives considered

- **Plain React with a separate backend framework, as the brief proposed.** Rejected: this
  program's standing stack rule exists precisely so a maintainer does not have to learn a
  different frontend and backend combination per project, and CitationGuard's own domain
  gives no reason strong enough to justify the one-off cost.
- **A Node.js backend to match a Next.js-only stack end to end.** Rejected: this program's
  backend is Python and FastAPI for every project, chosen for its typed, async, strict-mypy
  ecosystem and this project's own need for an HTTP client (httpx) against Crossref and
  judge provider APIs, which Python serves as well as any Node alternative would.
