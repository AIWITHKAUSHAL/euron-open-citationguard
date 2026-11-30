# Changelog

All notable changes to this project are documented in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-11-30

### Fixed

- `citationguard-cli init` now sends the CSRF header on the API key creation call, so the
  documented first-run sign-in no longer fails with a misleading 403.
- `make test-integration` works: the missing `scripts/test-db.sh` is added, and the unused
  `test-matrix` target (this project has no backend combinations to matrix) is removed.

### Added

- `apps/web`: the full Next.js 15 dashboard. Sign in, Overview, Documents (upload and
  detail with versions and runs), Citation Checker (ad hoc DOI/URL verification),
  Verification Runs (history, detail with citations, claims, evidence and judge reveal,
  and a comparison view between two runs), Reports (JSON/CSV export), Audit log, and
  Settings (members, API keys). Dark and light themes, responsive to phone width, every
  screen's server state through TanStack Query hooks, a typed API client generated from
  the OpenAPI schema with the cookie CSRF header wired in automatically for every
  mutation.
- Initial repository scaffold: control plane (auth, organizations, API keys, audit log),
  the Crossref source client and its mock, and deterministic citation extraction and
  classification.
