"""Document upload and versioning: a document's raw content never changes in place
(docs/PLAN.md's AC9). Re-uploading creates a new DocumentVersion; a verification run
always pins exactly one version, so a past run's results stay meaningful even after the
document is edited."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from citationguard.audit.service import Actor, audit
from citationguard.core.errors import NotFoundError
from citationguard.documents.models import Document, DocumentVersion


async def create_document(
    session: AsyncSession, organization_id: uuid.UUID, name: str, raw_text: str, actor: Actor
) -> tuple[Document, DocumentVersion]:
    document = Document(organization_id=organization_id, name=name, created_by=actor.id)
    session.add(document)
    await session.flush()
    version = DocumentVersion(document_id=document.id, version_number=1, raw_text=raw_text)
    session.add(version)
    audit(session, actor, "document.created", "document", document.id, name=name)
    await session.commit()
    return document, version


async def get_document(
    session: AsyncSession, organization_id: uuid.UUID, document_id: uuid.UUID
) -> Document:
    document = await session.get(Document, document_id)
    if document is None or document.organization_id != organization_id:
        raise NotFoundError("Document not found")
    return document


async def list_documents(session: AsyncSession, organization_id: uuid.UUID) -> list[Document]:
    result = await session.scalars(
        select(Document)
        .where(Document.organization_id == organization_id)
        .order_by(Document.created_at.desc())
    )
    return list(result.all())


async def latest_version(session: AsyncSession, document_id: uuid.UUID) -> DocumentVersion:
    version = await session.scalar(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
    )
    if version is None:
        raise NotFoundError("Document version not found")
    return version


async def get_version(
    session: AsyncSession, organization_id: uuid.UUID, document_id: uuid.UUID, version_id: uuid.UUID
) -> DocumentVersion:
    await get_document(session, organization_id, document_id)  # raises if cross-org
    version = await session.get(DocumentVersion, version_id)
    if version is None or version.document_id != document_id:
        raise NotFoundError("Document version not found")
    return version


async def list_versions(session: AsyncSession, document_id: uuid.UUID) -> list[DocumentVersion]:
    result = await session.scalars(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version_number.desc())
    )
    return list(result.all())


async def create_version(
    session: AsyncSession,
    organization_id: uuid.UUID,
    document_id: uuid.UUID,
    raw_text: str,
    actor: Actor,
) -> DocumentVersion:
    document = await get_document(session, organization_id, document_id)
    next_number = (
        await session.scalar(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == document.id
            )
        )
        or 0
    ) + 1
    version = DocumentVersion(
        document_id=document.id, version_number=next_number, raw_text=raw_text
    )
    session.add(version)
    audit(
        session,
        actor,
        "document.version_created",
        "document",
        document.id,
        version_number=next_number,
    )
    await session.commit()
    return version
