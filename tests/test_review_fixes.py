"""Regression tests for the code-review fixes on ticket 01."""

from typing import Any

import pytest

from deliberation.application.config import EngineConfig
from deliberation.application.ports import LlmResponse
from deliberation.application.service import DeliberationError, DeliberationService
from deliberation.domain.events import Event, Usage
from deliberation.domain.ledger import Ledger
from deliberation.domain.rules import ChallengeRules
from deliberation.domain.turns import (
    ChallengeResponse,
    Confidence,
    NewChallenge,
    NewItem,
    ProposerTurn,
)


def test_concession_on_a_gap_is_a_substantive_change():
    ledger = Ledger()
    ledger.start_round(1)
    gap = NewChallenge(
        target=None,
        gap="No confidentiality rule is stated",
        severity="blocking",
        challenge="Who may see another team's contacts?",
        scenario="Two project teams share a ministry contact.",
        resolution_hint="Name the confidentiality rule.",
    )
    ledger.admit_challenges([gap], ChallengeRules())
    ledger.start_round(2)
    assert not ledger.changed_this_round

    turn = ProposerTurn(
        responses=[
            ChallengeResponse(
                challenge_id="C1",
                action="concede",
                argument="The governance team must set the confidentiality rule.",
            )
        ],
        new_items=[],
        message="Conceded the gap.",
        confidence=Confidence(score=0.5, reason="conceded"),
    )
    ledger.apply_proposer_turn(turn)
    assert "C1" in ledger.changed_this_round


def test_new_item_linking_an_unknown_challenge_is_reported():
    ledger = Ledger()
    ledger.start_round(1)
    turn = ProposerTurn(
        responses=[],
        new_items=[NewItem(kind="scope_in", text="A thing", answers_challenge="C99")],
        message="Opening.",
        confidence=Confidence(score=0.5, reason="opening"),
    )
    violations = ledger.apply_proposer_turn(turn)
    assert any(v.kind == "unknown_id" for v in violations)
    assert ledger.items["S1"].answers_challenge is None


class ScriptedLlm:
    def __init__(self, script: list[dict[str, Any]]) -> None:
        self._script = list(script)

    def complete(
        self,
        *,
        model: str,
        temperature: float,
        system_prompt: str,
        briefing: str,
        tool_schema: dict[str, Any],
    ) -> LlmResponse:
        return LlmResponse(arguments=self._script.pop(0), usage=Usage())


class RecordingSink:
    def __init__(self) -> None:
        self.events: list[Event] = []

    def emit(self, event: Event) -> None:
        self.events.append(event)


class StaticPrompts:
    def get(self, role: str) -> str:
        return f"You are the {role}."


def _conf() -> dict[str, Any]:
    return {"score": 0.5, "reason": "steady"}


def test_summarizer_invalid_twice_emits_run_failed():
    script: list[dict[str, Any]] = [
        {
            "responses": [],
            "new_items": [{"kind": "scope_in", "text": "Track contacts"}],
            "message": "Opening.",
            "confidence": _conf(),
        },
        {
            "verdicts": [],
            "new_challenges": [],
            "message": "No challenges yet.",
            "satisfied": False,
            "confidence": _conf(),
        },
        {"responses": [], "new_items": [], "message": "Holding.", "confidence": _conf()},
        {
            "verdicts": [],
            "new_challenges": [],
            "message": "Satisfied.",
            "satisfied": True,
            "confidence": _conf(),
        },
        {},  # summarizer invalid
        {},  # summarizer invalid again
    ]
    sink = RecordingSink()
    service = DeliberationService(ScriptedLlm(script), StaticPrompts(), [sink], EngineConfig())
    with pytest.raises(DeliberationError):
        service.run("Track contacts.", "Government CRM.")
    assert sink.events[-1].type == "run_failed"
