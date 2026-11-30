# Troubleshooting

## `make up` hangs or fails on first start

The Terraform one-shot against Floci (provisioning the `local-floci` environment) can take
a couple of minutes on the first run. Check progress with `make logs SERVICE=floci` and
`make ps`. If a container keeps restarting, `make down` and `make up` again; Compose
volumes persist Postgres and Redis data between runs, so you do not lose demo data by
restarting the stack itself (only `make down` removes volumes).

## A verification run stays `queued` forever

No worker is running. Check `make ps`; `make logs SERVICE=worker` should show
`verification_run.started`/`verification_run.finished` lines as runs complete. If the
worker container exited, check its logs for a startup error (usually a database connection
problem) before restarting it.

## `citationguard-cli init` fails with "could not create an API key"

The signed-in account's role in its organization is below `admin`. Only `owner` and `admin`
roles can mint API keys (`POST /api/v1/orgs/{id}/api-keys`); ask an owner or admin of that
organization to create one for you, or sign in with an account that has that role.

## Sign-in fails with "Too many failed attempts"

Five failed password attempts lock the account for 15 minutes
(`auth/service.py`'s `MAX_FAILURES`/`LOCKOUT`), tracked in Postgres regardless of whether
Redis is up. Wait, or clear `users.locked_until` for that account directly in Postgres if
you are the operator and need faster access during development.

## A citation that should resolve comes back `invalid`

Check whether `MOCK_SOURCE_URL` is set and pointing at the mock source service
(`http://mock-source:5950` inside Compose): the mock service deliberately returns
non-resolving responses for specific test DOIs it recognizes, which is correct behavior in
the demo and in tests, not a bug. Against the real Crossref API, confirm the DOI is
syntactically correct and that `SOURCE_CONTACT_EMAIL` is set (Crossref's polite pool can
rate-limit requests with no contact identification more aggressively).

## Every claim near a citation comes back `invalid_citation`, even though the citation looks fine

This is the deterministic-first path working as designed
([ADR-0006](../architecture/adr/0006-deterministic-first-verification.md)): if the
citation's own `status` is `invalid` or `broken`, its claims are always
`invalid_citation` with zero judge calls, regardless of how plausible the claim text
itself reads. Check the citation's own resolution status on the run detail screen first;
fixing the citation (a correct DOI, a live URL) is what changes this, not re-running
verification on the same text.

## A judge call's `same_family_warning` is `true` and I did not expect it

The configured judge provider matches whatever the document declares as its own
generation source family. This is not an error: it is the structural bias disclosure
[ADR-0004](../architecture/adr/0004-cross-family-judge-bias-mitigation.md) describes.
Configure a judge from a different provider family, or treat the flagged verdicts with
appropriate skepticism; the warning is informational, not a blocking condition.

## `make e2e` or `make qa` cannot sign in

Both read the demo password from `deploy/compose/.env` (`CG_DEMO_PASSWORD`), which only
exists after `make env` (run automatically by `make up`) and only matches the demo account
after `make demo` has actually run. Run `make up && make demo` before either suite.

## `make sanitize` fails

It scans for secrets, cloud account identifiers, and the Unicode em dash (U+2014) or en
dash (U+2013) anywhere in the committable tree, including inside SVGs and Markdown. Run
`scripts/check-sanitization.sh` directly to see which file and line it flagged, and replace
the character with a colon, a comma, parentheses, a full stop, or the word "to" for a
range, matching the rest of this repository's prose.

## Terraform `plan` shows unexpected changes on a second `tf-aws-on-floci` run

`make tf-aws-on-floci` asserts the second plan shows no additions or replacements; an
in-place update for an attribute Floci does not persist across the emulator's own restart
is expected and does not fail the run, but a new resource or a forced replacement does. See
[testing.md](testing.md#aws-environment-on-floci) for what the script actually does.
