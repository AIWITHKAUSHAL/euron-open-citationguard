"""Typed shapes for the JSON a running CitationGuard server returns, mirrored from
apps/api's own runs.schemas and reports.schemas (never re-derived or guessed)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Evidence:
    id: str
    passage: str
    source_url: str | None


@dataclass(frozen=True, slots=True)
class JudgeCall:
    id: str
    provider: str
    model: str
    rubric_version: str
    is_same_family_as_document: bool
    raw_response: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Claim:
    id: str
    citation_id: str
    claim_text: str
    status: str
    evidence: tuple[Evidence, ...] = ()
    judge_call: JudgeCall | None = None


@dataclass(frozen=True, slots=True)
class Citation:
    id: str
    kind: str
    raw_text: str
    status: str
    doi: str | None
    url: str | None
    resolved_title: str | None
    claims: tuple[Claim, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class VerificationRun:
    id: str
    status: str
    document_version_id: str
    citations: tuple[Citation, ...] = ()


@dataclass(frozen=True, slots=True)
class VerificationReport:
    run: VerificationRun
    composite_score: float | None


def evidence_from_json(data: dict[str, Any]) -> Evidence:
    return Evidence(id=data["id"], passage=data["passage"], source_url=data.get("source_url"))


def judge_call_from_json(data: dict[str, Any] | None) -> JudgeCall | None:
    if data is None:
        return None
    return JudgeCall(
        id=data["id"],
        provider=data["provider"],
        model=data["model"],
        rubric_version=data["rubric_version"],
        is_same_family_as_document=data["is_same_family_as_document"],
        raw_response=data.get("raw_response", {}),
    )


def claim_from_json(data: dict[str, Any]) -> Claim:
    return Claim(
        id=data["id"],
        citation_id=data["citation_id"],
        claim_text=data["claim_text"],
        status=data["status"],
        evidence=tuple(evidence_from_json(e) for e in data.get("evidence", [])),
        judge_call=judge_call_from_json(data.get("judge_call")),
    )


def citation_from_json(data: dict[str, Any]) -> Citation:
    return Citation(
        id=data["id"],
        kind=data["kind"],
        raw_text=data["raw_text"],
        status=data["status"],
        doi=data.get("doi"),
        url=data.get("url"),
        resolved_title=data.get("resolved_title"),
        claims=tuple(claim_from_json(c) for c in data.get("claims", [])),
    )


def run_from_json(data: dict[str, Any]) -> VerificationRun:
    return VerificationRun(
        id=data["id"],
        status=data["status"],
        document_version_id=data["document_version_id"],
        citations=tuple(citation_from_json(c) for c in data.get("citations", [])),
    )


def report_from_json(data: dict[str, Any]) -> VerificationReport:
    return VerificationReport(
        run=run_from_json(data["run"]), composite_score=data.get("composite_score")
    )
