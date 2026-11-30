from __future__ import annotations

import uuid

from fastapi import APIRouter

from citationguard.audit.service import Actor
from citationguard.core.deps import SessionDep
from citationguard.orgs.dependencies import Member, Viewer
from citationguard.runs import service
from citationguard.runs.schemas import (
    VerificationRunCreate,
    VerificationRunDetailOut,
    VerificationRunOut,
)

router = APIRouter(prefix="/api/v1/orgs/{org_id}/runs", tags=["runs"])


@router.post("", response_model=VerificationRunOut, summary="Queue a verification run")
async def queue_run(
    org_id: uuid.UUID, body: VerificationRunCreate, actor: Member, session: SessionDep
) -> VerificationRunOut:
    audit_actor = Actor(actor.id, actor.email, org_id, actor.role, actor.ip)
    return await service.queue_run_for_version(
        session, org_id, body.document_id, body.document_version_id, audit_actor
    )


@router.get("", response_model=list[VerificationRunOut], summary="List verification runs")
async def list_runs(org_id: uuid.UUID, _: Viewer, session: SessionDep) -> list[VerificationRunOut]:
    return await service.list_runs(session, org_id)


@router.get(
    "/{run_id}", response_model=VerificationRunDetailOut, summary="One verification run, in full"
)
async def get_run(
    org_id: uuid.UUID, run_id: uuid.UUID, _: Viewer, session: SessionDep
) -> VerificationRunDetailOut:
    return await service.get_run_detail(session, org_id, run_id)
