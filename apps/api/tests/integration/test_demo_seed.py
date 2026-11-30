"""AC11: ``make demo`` seeds a realistic, genuinely mixed-verdict document, with no
configuration. Runs the real seed function against real Postgres, Redis, the mock source
service and the mock judge, then queries the actually-seeded rows (not just the seed
command's exit code)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from citationguard.citations.models import Citation, Claim
from citationguard.core.container import Container
from citationguard.demo.seed import OWNER_EMAIL
from citationguard.demo.seed import run as seed_run
from citationguard.orgs.models import Organization
from citationguard.runs.models import VerificationRun
from citationguard.users.models import User
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


async def test_ac11_demo_seed_produces_a_genuinely_mixed_verdict_document(api: Api) -> None:
    import citationguard.demo.seed as seed_module

    settings = api.app.state.container.settings
    original_get_settings = seed_module.get_settings
    seed_module.get_settings = lambda: settings  # type: ignore[assignment]
    try:
        await seed_run()
        await seed_run()  # idempotent: a second run must not duplicate anything
    finally:
        seed_module.get_settings = original_get_settings  # type: ignore[assignment]

    container: Container = api.app.state.container
    async with container.db.sessionmaker() as session:
        owner = await session.scalar(select(User).where(User.email == OWNER_EMAIL))
        assert owner is not None

        org = await session.scalar(
            select(Organization).where(Organization.slug == "riverside-research")
        )
        assert org is not None

        runs = (
            await session.scalars(
                select(VerificationRun).where(VerificationRun.organization_id == org.id)
            )
        ).all()
        assert len(runs) == 1, "re-seeding must not duplicate runs"
        assert runs[0].status == "completed"

        citations = (
            await session.scalars(
                select(Citation).where(Citation.verification_run_id == runs[0].id)
            )
        ).all()
        assert len(citations) == 6

        claims = []
        for citation in citations:
            claims.extend(
                (await session.scalars(select(Claim).where(Claim.citation_id == citation.id))).all()
            )
        statuses = {c.status for c in claims}
        # A believable mixed-verdict document: at least verified, contradicted,
        # unsupported and invalid_citation must all genuinely appear, not just one state
        # repeated six times.
        assert {"verified", "contradicted", "unsupported", "invalid_citation"} <= statuses
