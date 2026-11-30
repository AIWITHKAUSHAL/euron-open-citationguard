# citationguard (API, worker and verification engine)

The Python package behind Euron Open CitationGuard: the dashboard and admin API
(`/api/v1`), the background worker that runs verifications, the Crossref source client
and its deterministic mock, and the deterministic citation extraction and resolution
engine used by the demo and the test suites.

```bash
uv sync
uv run citationguard --help          # serve, worker, migrate, openapi, create-owner, seed-demo
uv run pytest tests/unit             # no database, no network
make -C ../.. test-integration       # real Postgres and Redis
```

Layout and conventions: [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[docs/PLAN.md](../../docs/PLAN.md).
