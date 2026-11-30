from __future__ import annotations

import uuid

from fastapi import APIRouter

from citationguard.audit.service import Actor
from citationguard.core.deps import SessionDep
from citationguard.documents import service
from citationguard.documents.models import Document, DocumentVersion
from citationguard.documents.schemas import (
    DocumentCreate,
    DocumentOut,
    DocumentVersionCreate,
    DocumentVersionOut,
)
from citationguard.orgs.dependencies import Member, Viewer

router = APIRouter(prefix="/api/v1/orgs/{org_id}/documents", tags=["documents"])


def _version_out(version: DocumentVersion) -> DocumentVersionOut:
    return DocumentVersionOut(
        id=version.id,
        document_id=version.document_id,
        version_number=version.version_number,
        created_at=version.created_at,
    )


async def _document_out(session: SessionDep, document: Document) -> DocumentOut:
    version = await service.latest_version(session, document.id)
    return DocumentOut(
        id=document.id,
        organization_id=document.organization_id,
        name=document.name,
        latest_version=_version_out(version),
        created_at=document.created_at,
    )


@router.post("", response_model=DocumentOut, summary="Upload a document")
async def create_document(
    org_id: uuid.UUID, body: DocumentCreate, actor: Member, session: SessionDep
) -> DocumentOut:
    audit_actor = Actor(actor.id, actor.email, org_id, actor.role, actor.ip)
    document, _ = await service.create_document(
        session, org_id, body.name, body.raw_text, audit_actor
    )
    return await _document_out(session, document)


@router.get("", response_model=list[DocumentOut], summary="List documents")
async def list_documents(org_id: uuid.UUID, _: Viewer, session: SessionDep) -> list[DocumentOut]:
    documents = await service.list_documents(session, org_id)
    return [await _document_out(session, d) for d in documents]


@router.get("/{document_id}", response_model=DocumentOut, summary="One document")
async def get_document(
    org_id: uuid.UUID, document_id: uuid.UUID, _: Viewer, session: SessionDep
) -> DocumentOut:
    document = await service.get_document(session, org_id, document_id)
    return await _document_out(session, document)


@router.get(
    "/{document_id}/versions",
    response_model=list[DocumentVersionOut],
    summary="Every version of this document",
)
async def list_versions(
    org_id: uuid.UUID, document_id: uuid.UUID, _: Viewer, session: SessionDep
) -> list[DocumentVersionOut]:
    await service.get_document(session, org_id, document_id)  # raises if cross-org
    versions = await service.list_versions(session, document_id)
    return [_version_out(v) for v in versions]


@router.post(
    "/{document_id}/versions",
    response_model=DocumentVersionOut,
    summary="Upload a new version of this document",
)
async def create_version(
    org_id: uuid.UUID,
    document_id: uuid.UUID,
    body: DocumentVersionCreate,
    actor: Member,
    session: SessionDep,
) -> DocumentVersionOut:
    audit_actor = Actor(actor.id, actor.email, org_id, actor.role, actor.ip)
    version = await service.create_version(session, org_id, document_id, body.raw_text, audit_actor)
    return _version_out(version)
