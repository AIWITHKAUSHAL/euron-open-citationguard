# Architecture Decision Records

Each ADR captures one significant decision: the context that forced it, what we chose, and
what it costs us. ADRs are immutable once accepted. To revisit one, write a new ADR that
supersedes it.

| ADR | Decision | Status |
| --- | -------- | ------ |
| [0001](0001-no-aws-dependency-beyond-postgres-redis.md) | No kms, secrets-as-vault or storage modules; the app has no genuine AWS dependency beyond Postgres and Redis | Accepted |
| [0002](0002-secrets-manager-for-db-and-redis-credentials.md) | Secrets Manager seals DATABASE_URL and REDIS_URL, injected as ECS task secrets | Accepted |
| [0003](0003-versioned-reverification-never-overwrites.md) | Editing a document creates a new version; a verification run is immutable once created | Accepted |
| [0004](0004-cross-family-judge-bias-mitigation.md) | Cross-family judge by default, with a visible same-family warning | Accepted |
| [0005](0005-six-state-claim-classification.md) | Six explicit claim states, never a single pass/fail | Accepted |
| [0006](0006-deterministic-first-verification.md) | Deterministic checks always run before any judge call | Accepted |
| [0007](0007-python-fastapi-and-nextjs.md) | Python and FastAPI for the API, Next.js for the dashboard | Accepted |

**Template:** Status / Date, then Context, Decision, Consequences (good and bad), and
Alternatives considered.
