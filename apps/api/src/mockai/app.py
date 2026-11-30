"""Deterministic stand-in for a real LLM provider's chat/completion endpoints, used by the
claims domain's judge-based classifier, the demo and the integration test suite so none of
them need a real provider API key or network access.

Routes answer at the same real paths the OpenAI and Anthropic APIs expose
(``/chat/completions``, ``/messages``), so pointing CitationGuard's judge base URL at a
real provider's origin instead of this mock needs no code change (see core/config.py's
Settings.judge_base_url and MOCK_AI_URL).

Scoring convention, shared with verifiers/mock_judge.py's in-process equivalent used by
unit tests: the prompt always embeds the claim text and the retrieved evidence passage
(see verifiers/judge.py's ``_rubric_prompt``). This mock never calls a real model: it
decides the verdict from the embedded evidence passage itself using a simple numeric
overlap heuristic (shared claim numbers present in the evidence => verified; evidence
present but a different number => contradicted; no evidence passage at all => unsupported
would already have been decided deterministically before reaching a judge, so this mock
only ever needs to tell verified apart from contradicted and partially_supported), plus a
keyword override so a test can force an exact state by writing it into the claim text.
"""

from __future__ import annotations

import json
import re

from fastapi import FastAPI, Request

app = FastAPI(title="citationguard mock AI/judge service")

_CALL_COUNTS: dict[str, int] = {"chat-completions": 0, "messages": 0}

_KEYWORD_OVERRIDE: list[tuple[str, str]] = [
    ("force-verified", "verified"),
    ("force-partially-supported", "partially_supported"),
    ("force-unsupported", "unsupported"),
    ("force-contradicted", "contradicted"),
    ("force-inconclusive", "inconclusive"),
]

_NUMBER = re.compile(r"\d+(?:\.\d+)?")
# A number immediately followed by "percent" or "%" is the figure a claim is actually
# making ("flagged 97 percent"); an incidental number elsewhere in the same sentence
# (e.g. a shared sample size, "240 participants") must never mask a contradiction on the
# figure that is the claim's actual point, so percentage figures are checked first and
# take priority over the full, unfiltered number set.
_PERCENT = re.compile(r"\d+(?:\.\d+)?\s*(?:percent|%)")


def _classify(prompt: str) -> tuple[str, str]:
    lowered = prompt.lower()
    for keyword, status in _KEYWORD_OVERRIDE:
        if keyword in lowered:
            return status, f"mock judge forced {status} by the '{keyword}' keyword"

    claim_match = re.search(r"claim:\s*(.+?)\n", prompt, re.IGNORECASE)
    evidence_match = re.search(r"evidence passage:\s*(.+?)\n\n", prompt, re.IGNORECASE | re.DOTALL)
    claim_text = claim_match.group(1) if claim_match else ""
    evidence_text = evidence_match.group(1) if evidence_match else ""

    if not evidence_text.strip():
        return "unsupported", "mock judge found no evidence passage to check the claim against"

    claim_percents = set(_NUMBER.findall(" ".join(_PERCENT.findall(claim_text))))
    evidence_percents = set(_NUMBER.findall(" ".join(_PERCENT.findall(evidence_text))))
    if claim_percents and evidence_percents:
        if claim_percents & evidence_percents:
            return "verified", "mock judge found the claim's percentage in the evidence passage"
        return (
            "contradicted",
            "mock judge found the evidence states a different percentage than the claim",
        )

    claim_numbers = set(_NUMBER.findall(claim_text))
    evidence_numbers = set(_NUMBER.findall(evidence_text))
    if not claim_numbers:
        # A claim with no specific figure to check is scored on topical overlap alone:
        # any shared word of length 5+ is treated as the claim being discussed at all.
        claim_words = set(re.findall(r"[a-z]{5,}", claim_text.lower()))
        evidence_words = set(re.findall(r"[a-z]{5,}", evidence_text.lower()))
        if claim_words & evidence_words:
            return "verified", "mock judge found the claim's subject matter in the evidence"
        return "unsupported", "mock judge found no overlap between the claim and the evidence"

    if claim_numbers & evidence_numbers:
        return "verified", "mock judge found the claim's figures in the evidence passage"
    return "contradicted", "mock judge found the evidence states a different figure than the claim"


def _respond(prompt: str) -> str:
    status, reasoning = _classify(prompt)
    return json.dumps({"status": status, "reasoning": reasoning})


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/stats")
async def stats() -> dict[str, int]:
    return dict(_CALL_COUNTS)


@app.post("/reset", summary="Test helper: zero every call counter")
async def reset() -> dict[str, int]:
    for key in _CALL_COUNTS:
        _CALL_COUNTS[key] = 0
    return dict(_CALL_COUNTS)


@app.post("/chat/completions", summary="Stand-in for the real OpenAI chat completions endpoint")
async def chat_completions(request: Request) -> dict[str, object]:
    _CALL_COUNTS["chat-completions"] += 1
    body = await request.json()
    model = body.get("model", "mock-model")
    prompt = " ".join(m.get("content", "") for m in body.get("messages", []))
    content = _respond(prompt)
    return {
        "id": "mock-completion",
        "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}}],
    }


@app.post("/messages", summary="Stand-in for the real Anthropic messages endpoint")
async def messages(request: Request) -> dict[str, object]:
    _CALL_COUNTS["messages"] += 1
    body = await request.json()
    model = body.get("model", "mock-model")
    prompt = " ".join(m.get("content", "") for m in body.get("messages", []))
    content = _respond(prompt)
    return {
        "id": "mock-message",
        "model": model,
        "content": [{"type": "text", "text": content}],
    }
