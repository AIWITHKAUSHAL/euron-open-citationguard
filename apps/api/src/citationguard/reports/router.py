from __future__ import annotations

import uuid

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from citationguard.core.deps import SessionDep
from citationguard.orgs.dependencies import Viewer
from citationguard.reports import service
from citationguard.reports.schemas import VerificationReportOut

router = APIRouter(prefix="/api/v1/orgs/{org_id}/runs/{run_id}/report", tags=["reports"])


@router.get("", response_model=VerificationReportOut, summary="The run's verification report")
async def get_report(
    org_id: uuid.UUID, run_id: uuid.UUID, _: Viewer, session: SessionDep
) -> VerificationReportOut:
    detail, score = await service.report_json(session, org_id, run_id)
    return VerificationReportOut(run=detail, composite_score=score)


@router.get(
    ".csv",
    response_class=PlainTextResponse,
    summary="The run's verification report, as CSV",
)
async def get_report_csv(
    org_id: uuid.UUID, run_id: uuid.UUID, _: Viewer, session: SessionDep
) -> PlainTextResponse:
    csv_text = await service.report_csv(session, org_id, run_id)
    return PlainTextResponse(
        csv_text,
        media_type="text/csv",
        headers={"content-disposition": f'attachment; filename="run-{run_id}-report.csv"'},
    )
