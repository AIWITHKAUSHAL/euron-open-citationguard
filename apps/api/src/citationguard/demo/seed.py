"""Seed data: a real organization, three users with distinct roles, a real document with
a genuine mix of valid, retracted, broken and fabricated citations, run through the same
worker code path the product actually runs (``run_verification``), never a fabricated
Citation/Claim row. The seeded document's claims genuinely land on five of the six
classification states (AC11): verified, contradicted, unsupported, invalid_citation and
inconclusive (one per citation, decided by the real mock source and mock judge services,
not staged).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from citationguard.audit.service import Actor
from citationguard.core.config import get_settings
from citationguard.core.container import Container
from citationguard.core.security import hash_password
from citationguard.documents.models import Document, DocumentVersion
from citationguard.documents.service import create_document
from citationguard.orgs.models import Membership, Organization
from citationguard.runs.models import VerificationRun
from citationguard.runs.service import claim_next_run, queue_run, run_verification
from citationguard.users.models import User

OWNER_EMAIL = "owner@citationguard.demo"
EDITOR_EMAIL = "noor@citationguard.demo"
VIEWER_EMAIL = "diego@citationguard.demo"

_DOCUMENT_NAME = "A Survey of Automated Citation Verification"
_DOCUMENT_TEXT = """\
Automated citation verification has improved substantially in recent years. In a \
randomized trial of 240 participants, the proposed method correctly flagged 97 percent \
of fabricated references (10.1000/valid-paper).

Some claims of accuracy do not hold up under scrutiny. A separate widely cited paper \
reports the same method flagged 97 percent of fabricated references across 240 \
participants (10.1000/contradicted-paper).

Earlier benchmarking work exists but reports no further detail (10.1000/no-abstract-paper).

One frequently cited result in this area has since been withdrawn by its authors \
(10.1000/retracted-paper).

A commonly referenced dataset is no longer reachable at its original location \
(https://example.com/citationguard-demo-dataset-that-is-gone).

A widely repeated claim attributes a breakthrough result to a paper that does not exist \
in the citation registry (10.9999/this-doi-was-never-registered).
"""


async def _ensure_user(session: AsyncSession, email: str, name: str, password_hash: str) -> User:
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, name=name, password_hash=password_hash)
        session.add(user)
        await session.flush()
    else:
        # Re-seeding must keep logging in with CG_DEMO_PASSWORD, even if an earlier run
        # used a different value: a stale hash here would silently lock out the printed
        # demo credentials the next time make demo runs.
        user.password_hash = password_hash
    return user


async def _ensure_membership(
    session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID, role: str
) -> None:
    existing = await session.scalar(
        select(Membership).where(
            Membership.organization_id == org_id, Membership.user_id == user_id
        )
    )
    if existing is None:
        session.add(Membership(organization_id=org_id, user_id=user_id, role=role))
    else:
        existing.role = role


async def run() -> None:
    settings = get_settings()
    container = Container.build(settings)
    password_hash = hash_password(settings.demo_password)

    try:
        async with container.db.sessionmaker() as session:
            owner = await _ensure_user(session, OWNER_EMAIL, "Demo Owner", password_hash)
            editor = await _ensure_user(session, EDITOR_EMAIL, "Noor Haddad", password_hash)
            viewer = await _ensure_user(session, VIEWER_EMAIL, "Diego Fuentes", password_hash)

            org = await session.scalar(
                select(Organization).where(Organization.slug == "riverside-research")
            )
            if org is None:
                org = Organization(name="Riverside Research", slug="riverside-research")
                session.add(org)
                await session.flush()

            await _ensure_membership(session, org.id, owner.id, "owner")
            await _ensure_membership(session, org.id, editor.id, "member")
            await _ensure_membership(session, org.id, viewer.id, "viewer")
            await session.commit()

            actor = Actor(owner.id, owner.email, org.id, "owner")

            document = await session.scalar(
                select(Document).where(
                    Document.organization_id == org.id, Document.name == _DOCUMENT_NAME
                )
            )
            # Idempotent: a fresh make demo must not pile up duplicate documents or runs
            # on every restart, the same discipline every demo seed in this program
            # follows.
            if document is not None:
                existing_runs = (
                    await session.scalars(
                        select(VerificationRun).where(VerificationRun.organization_id == org.id)
                    )
                ).all()
                if existing_runs:
                    print(f"seeded organization {org.name} ({org.slug}), run already present")
                    print(f"demo password: {settings.demo_password}")
                    print(f"sign in as {OWNER_EMAIL}, {EDITOR_EMAIL} or {VIEWER_EMAIL}")
                    return
            else:
                document, _version = await create_document(
                    session, org.id, _DOCUMENT_NAME, _DOCUMENT_TEXT, actor
                )

            run_out = await queue_run(session, org.id, document.id, actor)
            await session.commit()

        async with container.db.sessionmaker() as session:
            claimed = await claim_next_run(session, "demo-seed")
            assert claimed is not None, f"expected to claim run {run_out.id}, queue was empty"
            assert claimed.id == run_out.id, f"expected to claim run {run_out.id}, got {claimed.id}"
            await session.commit()
            run = await session.get(VerificationRun, run_out.id)
            assert run is not None
            await run_verification(session, settings, container.http, run)

        async with container.db.sessionmaker() as session:
            version = await session.get(DocumentVersion, run.document_version_id)
            assert version is not None
            print(f"seeded organization {org.name} ({org.slug}) with document {document.name!r}")
            print(f"run {run.id} finished with status {run.status}")
            print(f"demo password: {settings.demo_password}")
            print(f"sign in as {OWNER_EMAIL}, {EDITOR_EMAIL} or {VIEWER_EMAIL}")
    finally:
        await container.close()
