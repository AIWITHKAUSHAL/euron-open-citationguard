# Testing

CitationGuard has eight layers of automated checks. Each proves something different. Counts
below were obtained by running each command directly against this repository (see the
final report for the exact invocation behind each number).

| Layer | Command | Needs | Proves |
| --- | --- | --- | --- |
| Static | `make lint typecheck` | uv, pnpm | ruff, mypy `--strict`, ESLint and TypeScript strict across the API and dashboard |
| Unit, API (80) | `make test` (API half) | uv | Pure logic: security primitives, citation extraction and resolution, claim extraction and classification, judge rubric parsing and same-family detection, config guards, report shaping, role checks |
| Unit, web (64) | `make test` (web half) | pnpm | Vitest: formatting, error envelope shaping, status/claim-state labels, role checks, claim matching, the typed API client |
| SDK unit (18) | `uv run pytest tests/unit` in `sdk/python` | uv | The Python SDK's `CitationGuard` client and `citationguard-cli` against a mocked transport, no real server |
| Integration (11) | `make test-integration` | Docker | The real API against Postgres, Redis and the mock source/judge services over HTTP, one test per acceptance criterion in `docs/PLAN.md` |
| Browser e2e (18) | `make e2e` | `make up && make demo` | Every primary user journey in Playwright: sign-in, document upload and verification, the Citation Checker, run comparison, reports, audit log, settings |
| Browser QA (40/40) | `make qa` | `make up && make demo` | Every dashboard page in light and dark, desktop and phone: no console errors, failed requests, broken images or overflow |
| Infrastructure | `make tf-validate tf-lint tf-security sanitize` | Docker | Terraform validity for three environments, tflint, checkov, and no secrets, cloud identifiers or em/en dashes in the tree |
| AWS on Floci | `make tf-aws-on-floci` | Docker | The full `aws-dev` environment plans, applies, re-plans with no diff, and destroys against a throwaway Floci |

## Unit tests

```bash
make test
```

No database, no network.

**API (`apps/api/tests/unit`, 80 tests across 12 files):** `core/test_security.py` (14,
password hashing, session issuing and decoding, API key generation and parsing,
constant-time comparison), `core/test_text.py` (5), `verifiers/test_judge.py` (10, rubric
rendering, response parsing tolerant of surrounding prose, strict on an unparseable or
out-of-vocabulary status, same-family detection), `orgs/test_roles.py` (4),
`citations/test_resolve.py` (6), `citations/test_extract.py` (8, DOI/URL/reference-line
extraction from real sample text), `sources/test_mocksource.py` (3),
`sources/test_abstract.py` (4), `sources/test_client.py` (5), `reports/test_service.py` (4),
`claims/test_service.py` (9), `claims/test_extract.py` (5).

**Web (`apps/web/test`, 64 tests across 6 files, Vitest):** `lib/roles.test.ts` (6),
`lib/errors.test.ts` (18), `lib/status.test.ts` (12), `features/match-claims.test.ts` (5),
`lib/client.test.ts` (4), `lib/format.test.ts` (19).

**SDK (`sdk/python/tests/unit`, 18 tests across 2 files):** `test_client.py` (10),
`test_cli.py` (8), both against a mocked HTTP transport, no running server required.

## Integration tests

```bash
make test-integration
```

`apps/api/tests/integration` runs 11 tests, one per acceptance criterion in
[PLAN.md](../PLAN.md#acceptance-criteria-each-is-an-automated-test), against the real API,
Postgres, Redis and the mock source/judge services over HTTP:

| Test | Acceptance criterion |
| --- | --- |
| `test_ac1_sdk_style_flow_verifies_a_document_out_of_the_box` | `make up` starts everything; the SDK verifies a document with no other configuration |
| `test_ac2_deterministic_classification_needs_zero_judge_calls_for_bad_citations` | Citation extraction and deterministic classification, judge call count asserted at zero |
| `test_ac3_valid_doi_resolves_with_real_metadata_from_the_mock_source` | Real (mocked) Crossref resolution and metadata-consistency check |
| `test_ac4_retraction_is_flagged_distinctly_from_invalid` | Retraction flagged distinctly from invalid |
| `test_ac5_six_state_classification_boundary_cases` | All six claim states, correct boundary cases |
| `test_ac6_same_family_judge_warning_is_never_raised_for_the_mock_path` | Same-family judge warning detection |
| `test_ac7_evidence_and_raw_judge_response_are_stored_and_retrievable` | Evidence and raw judge response stored and auditable |
| `test_ac8_report_always_shows_the_breakdown_alongside_any_composite_score` | The report never shows a bare score |
| `test_ac9_reverification_creates_a_new_run_version_without_overwriting` | Re-verification versions, never overwrites |
| `test_ac10_cross_org_404_on_documents_and_runs` | Tenant isolation |
| `test_ac11_demo_seed_produces_a_genuinely_mixed_verdict_document` (in `test_demo_seed.py`) | `make demo` seeds a believable mixed-verdict document |

## Browser end-to-end tests

```bash
make up && make demo
make e2e
```

Playwright (Chromium), 18 tests across 4 suites: `01-auth.spec.ts`,
`02-documents-and-verification.spec.ts`, `03-checker-and-comparison.spec.ts`,
`04-reports-audit-settings.spec.ts`. Covers sign-in, uploading a document with a genuine
mix of valid, broken, fabricated and retracted citations, watching a run complete, opening
the report and a claim's evidence and judge reveal, re-verifying and comparing two runs,
ad hoc DOI/URL verification through the Citation Checker, report export, the audit log, and
settings (members, API keys).

## Browser QA sweep

```bash
make qa
```

`scripts/qa/qa.mjs` (Puppeteer) visits every dashboard page (`/login`, `/`, `/documents`,
a document detail, `/checker`, `/runs`, a run detail, a run comparison, `/reports`,
`/audit`, `/settings`) in light and dark at desktop (1440x900) and phone (390x844) width,
saves full-page screenshots, and fails on console errors, failed or 4xx/5xx requests,
broken images, rendered error states or horizontal overflow. The final clean run covered
40 page/theme/width combinations with zero failures. The curated desktop and dark-mode
captures become `docs/assets/screenshots/`; scratch screenshots are deleted after review.

## Infrastructure

```bash
make tf-validate tf-lint tf-security sanitize
```

`terraform validate` across `local-floci`, `aws-dev` and `aws-prod`; `tflint` across every
module and environment; `checkov` against the full Terraform tree; `scripts/check-sanitization.sh`
for secrets, cloud account identifiers, and em or en dashes anywhere in the committable tree.

## AWS environment on Floci

```bash
make tf-aws-on-floci
```

Copies `infra/terraform` to a temp directory, points the unmodified `aws-dev` environment
at a throwaway Floci, and runs plan, apply, a second plan (asserted to show no additions or
replacements) and destroy. `terraform validate` alone checks syntax and types, not what
happens at plan and apply time; this target is the only check that actually provisions
every resource the production environment describes, end to end, against a real AWS API
surface.
