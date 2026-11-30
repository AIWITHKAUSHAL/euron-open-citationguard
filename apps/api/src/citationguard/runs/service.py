"""Verification run orchestration: queuing, claiming (``FOR UPDATE SKIP LOCKED``, the
same pattern every worker in this program uses), and running a document version's
citations and claims end to end. ``run_verification`` is the one place extraction,
resolution, evidence retrieval and claim classification all come together; the worker
calls it after claiming a run, and nothing else writes a Citation, Claim, Evidence or
JudgeCall row."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from citationguard.audit.service import Actor, audit
from citationguard.citations.extract import extract_citations
from citationguard.citations.models import Citation, Claim, Evidence, JudgeCall
from citationguard.citations.resolve import resolve_citation
from citationguard.citations.schemas import CitationStatus
from citationguard.claims.extract import claim_text_for_citation
from citationguard.claims.service import classify_one, evidence_passage_for
from citationguard.core.config import Settings
from citationguard.core.errors import NotFoundError
from citationguard.documents.models import DocumentVersion
from citationguard.documents.service import get_document, latest_version
from citationguard.runs.models import VerificationRun
from citationguard.runs.schemas import (
    CitationOut,
    ClaimOut,
    EvidenceOut,
    JudgeCallOut,
    VerificationRunDetailOut,
    VerificationRunOut,
)
from citationguard.sources.client import CrossrefClient
from citationguard.verifiers.judge import JudgeConfig, JudgeProvider
from citationguard.verifiers.mock_judge import MockJudgeProvider
from citationguard.verifiers.providers import AnthropicCompatibleJudge, OpenAICompatibleJudge
from citationguard.verifiers.schema import ProviderFamily

# The document's own declared generation source, for the same-family judge warning
# (AC6). 0.1.0 has no per-document provider field to read yet (document authorship
# provenance is roadmap), so every document is treated as "other": a judge is never
# silently reported as same-family when there is nothing to actually compare it against.
_DOCUMENT_PROVIDER: ProviderFamily = "other"


def _run_out(run: VerificationRun) -> VerificationRunOut:
    return VerificationRunOut(
        id=run.id,
        organization_id=run.organization_id,
        document_version_id=run.document_version_id,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        created_at=run.created_at,
    )


async def queue_run(
    session: AsyncSession, organization_id: uuid.UUID, document_id: uuid.UUID, actor: Actor
) -> VerificationRunOut:
    return await queue_run_for_version(
        session, organization_id, document_id, document_version_id=None, actor=actor
    )


async def queue_run_for_version(
    session: AsyncSession,
    organization_id: uuid.UUID,
    document_id: uuid.UUID,
    document_version_id: uuid.UUID | None,
    actor: Actor,
) -> VerificationRunOut:
    await get_document(session, organization_id, document_id)  # raises if cross-org
    version: DocumentVersion | None
    if document_version_id is None:
        version = await latest_version(session, document_id)
    else:
        version = await session.get(DocumentVersion, document_version_id)
        if version is None or version.document_id != document_id:
            raise NotFoundError("Document version not found")
    assert version is not None
    run = VerificationRun(
        organization_id=organization_id, document_version_id=version.id, status="queued"
    )
    session.add(run)
    await session.flush()
    audit(session, actor, "verification_run.queued", "verification_run", run.id)
    await session.commit()
    return _run_out(run)


async def claim_next_run(session: AsyncSession, worker_id: str) -> VerificationRun | None:
    """Claim one queued verification run for this worker, or None if the queue is empty.
    Flushes, not commits: the caller's own transaction boundary decides when the row
    lock releases (the same pattern AgentEval's own claim_next_run uses)."""
    del worker_id  # no claimed_by column in 0.1.0's schema; kept for signature parity
    run = await session.scalar(
        select(VerificationRun)
        .where(VerificationRun.status == "queued")
        .order_by(VerificationRun.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if run is None:
        return None
    run.status = "running"
    run.started_at = datetime.now(UTC)
    await session.flush()
    return run


def _build_judge(settings: Settings, http: httpx.AsyncClient) -> tuple[JudgeProvider, JudgeConfig]:
    if settings.mock_ai_url:
        return MockJudgeProvider(), JudgeConfig(provider="mock", model="mock-judge")
    # Cross-family default (docs/PLAN.md's Verification methodology): judge with a
    # provider family different from whatever the document declares as its own
    # generation source, the structural mitigation for self-preference bias AgentEval's
    # own research established.
    judge_provider: ProviderFamily = "anthropic" if _DOCUMENT_PROVIDER == "openai" else "openai"
    base_url = settings.judge_base_url(judge_provider)
    if judge_provider == "anthropic":
        return AnthropicCompatibleJudge(http, base_url, "judge-key"), JudgeConfig(
            provider="anthropic", model="claude-judge"
        )
    return OpenAICompatibleJudge(http, base_url, "judge-key", "openai"), JudgeConfig(
        provider="openai", model="gpt-judge"
    )


async def run_verification(
    session: AsyncSession, settings: Settings, http: httpx.AsyncClient, run: VerificationRun
) -> VerificationRunOut:
    """Run one verification run end to end: extract every citation and claim from the
    pinned document version's text, resolve each citation (Crossref or the mock),
    retrieve evidence for anything that resolved, classify every claim, and write one
    Citation/Claim/Evidence/JudgeCall row per thing found. Mutates and returns the given
    run; commits once per citation, so progress is visible incrementally (the same
    pattern AgentEval's own run_evaluation uses)."""
    version = await session.get(DocumentVersion, run.document_version_id)
    if version is None:
        raise NotFoundError("Document version not found")

    source_client = CrossrefClient(http, settings.source_base_url(), settings.source_contact_email)
    judge, judge_config = _build_judge(settings, http)

    try:
        for extracted in extract_citations(version.raw_text):
            status, metadata = await resolve_citation(extracted, source_client, http)
            citation = Citation(
                verification_run_id=run.id,
                kind=extracted.kind.value,
                raw_text=extracted.raw_text,
                position=extracted.position,
                doi=extracted.doi,
                url=extracted.url,
                status=status.value,
                resolved_title=metadata.title if metadata else None,
            )
            session.add(citation)
            await session.flush()

            claim_text = claim_text_for_citation(
                version.raw_text, extracted.position, extracted.raw_text
            )
            evidence_passage = evidence_passage_for(status, metadata)
            result = await classify_one(
                claim_text, status, evidence_passage, judge, judge_config, _DOCUMENT_PROVIDER
            )

            claim = Claim(citation_id=citation.id, claim_text=claim_text, status=result.status)
            session.add(claim)
            await session.flush()

            if evidence_passage is not None and status == CitationStatus.VALID:
                session.add(
                    Evidence(claim_id=claim.id, passage=evidence_passage, source_url=extracted.url)
                )
            if result.raw_judge_response is not None:
                session.add(
                    JudgeCall(
                        claim_id=claim.id,
                        provider=str(result.judge_provider),
                        model=result.judge_model or "",
                        rubric_version=result.rubric_version or "",
                        is_same_family_as_document=result.same_family_warning,
                        raw_request={"prompt": result.judge_prompt or ""},
                        raw_response={"raw": result.raw_judge_response},
                        called_at=datetime.now(UTC),
                    )
                )
            await session.commit()

        run.status = "completed"
        run.finished_at = datetime.now(UTC)
        await session.commit()
    except Exception:
        # A failed flush or commit leaves the session's transaction unusable until it is
        # explicitly rolled back; only then can this run's own failure be recorded in a
        # fresh transaction (the exact lesson AgentEval's own run_evaluation documents).
        await session.rollback()
        run.status = "failed"
        run.finished_at = datetime.now(UTC)
        session.add(run)
        await session.commit()
        raise
    return _run_out(run)


async def get_run(
    session: AsyncSession, organization_id: uuid.UUID, run_id: uuid.UUID
) -> VerificationRun:
    run = await session.get(VerificationRun, run_id)
    if run is None or run.organization_id != organization_id:
        raise NotFoundError("Verification run not found")
    return run


def _claim_out(claim: Claim, evidence: list[Evidence], judge_call: JudgeCall | None) -> ClaimOut:
    return ClaimOut(
        id=claim.id,
        citation_id=claim.citation_id,
        claim_text=claim.claim_text,
        status=claim.status,
        evidence=[
            EvidenceOut(id=e.id, passage=e.passage, source_url=e.source_url) for e in evidence
        ],
        judge_call=(
            JudgeCallOut(
                id=judge_call.id,
                provider=judge_call.provider,
                model=judge_call.model,
                rubric_version=judge_call.rubric_version,
                is_same_family_as_document=judge_call.is_same_family_as_document,
                raw_request=judge_call.raw_request,
                raw_response=judge_call.raw_response,
                called_at=judge_call.called_at,
            )
            if judge_call is not None
            else None
        ),
    )


async def get_run_detail(
    session: AsyncSession, organization_id: uuid.UUID, run_id: uuid.UUID
) -> VerificationRunDetailOut:
    """One query per table (citations, claims, evidence, judge calls), never one query
    per row: a run with C citations and M claims per citation used to cost
    1 + C*(1 + M*2) round-trips, each a separate network hop to Postgres, slow enough
    under concurrent load to blow the dashboard's own 2 second poll budget while a run
    is in progress (observed: single-digit-second to high-single-digit-second responses
    for a handful of citations). Fetched once per table and resolved in-memory via a
    dict keyed by the owning row's id, the same fix this program's own CLAUDE.md
    documents for exactly this shape of bug."""
    run = await get_run(session, organization_id, run_id)
    citations = (
        await session.scalars(
            select(Citation)
            .where(Citation.verification_run_id == run.id)
            .order_by(Citation.position)
        )
    ).all()
    citation_ids = [c.id for c in citations]

    claims_by_citation: dict[uuid.UUID, list[Claim]] = {cid: [] for cid in citation_ids}
    all_claims: list[Claim] = []
    if citation_ids:
        all_claims = list(
            (
                await session.scalars(
                    select(Claim)
                    .where(Claim.citation_id.in_(citation_ids))
                    .order_by(Claim.created_at)
                )
            ).all()
        )
        for claim in all_claims:
            claims_by_citation[claim.citation_id].append(claim)

    claim_ids = [c.id for c in all_claims]
    evidence_by_claim: dict[uuid.UUID, list[Evidence]] = {cid: [] for cid in claim_ids}
    judge_call_by_claim: dict[uuid.UUID, JudgeCall] = {}
    if claim_ids:
        all_evidence = (
            await session.scalars(select(Evidence).where(Evidence.claim_id.in_(claim_ids)))
        ).all()
        for ev in all_evidence:
            evidence_by_claim[ev.claim_id].append(ev)
        all_judge_calls = (
            await session.scalars(select(JudgeCall).where(JudgeCall.claim_id.in_(claim_ids)))
        ).all()
        for jc in all_judge_calls:
            judge_call_by_claim[jc.claim_id] = jc

    citation_outs: list[CitationOut] = []
    for citation in citations:
        claim_outs = [
            _claim_out(
                claim,
                evidence_by_claim.get(claim.id, []),
                judge_call_by_claim.get(claim.id),
            )
            for claim in claims_by_citation.get(citation.id, [])
        ]
        citation_outs.append(
            CitationOut(
                id=citation.id,
                kind=citation.kind,
                raw_text=citation.raw_text,
                position=citation.position,
                doi=citation.doi,
                url=citation.url,
                status=citation.status,
                resolved_title=citation.resolved_title,
                claims=claim_outs,
            )
        )

    out = _run_out(run)
    return VerificationRunDetailOut(**out.model_dump(), citations=citation_outs)


async def list_runs(session: AsyncSession, organization_id: uuid.UUID) -> list[VerificationRunOut]:
    runs = await session.scalars(
        select(VerificationRun)
        .where(VerificationRun.organization_id == organization_id)
        .order_by(VerificationRun.created_at.desc())
    )
    return [_run_out(r) for r in runs]


async def list_runs_for_document(
    session: AsyncSession, organization_id: uuid.UUID, document_id: uuid.UUID
) -> list[VerificationRunOut]:
    await get_document(session, organization_id, document_id)  # raises if cross-org
    version_ids = (
        await session.scalars(
            select(DocumentVersion.id).where(DocumentVersion.document_id == document_id)
        )
    ).all()
    runs = await session.scalars(
        select(VerificationRun)
        .where(
            VerificationRun.organization_id == organization_id,
            VerificationRun.document_version_id.in_(version_ids),
        )
        .order_by(VerificationRun.created_at.desc())
    )
    return [_run_out(r) for r in runs]
