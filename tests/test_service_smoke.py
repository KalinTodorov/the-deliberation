"""Smoke test: the engine runs a two-Round Deliberation to a valid Satisfaction
Signal through the LLM port. The full scripted-path suite is ticket 02/03.
"""

from typing import Any

from deliberation.application.config import EngineConfig
from deliberation.application.ports import LlmResponse
from deliberation.application.service import DeliberationService
from deliberation.domain.events import Event, Usage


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


def confidence(score: float = 0.6) -> dict[str, Any]:
    return {"score": score, "reason": "steady"}


SCRIPT: list[dict[str, Any]] = [
    {  # Round 1 Proposer
        "responses": [],
        "new_items": [
            {"kind": "scope_in", "text": "Track the assigned contact per country"},
            {"kind": "assumption", "text": "Each country has one assigned contact"},
            {"kind": "success_criterion", "text": "Coordinator finds the contact in 10s"},
        ],
        "message": "Opening proposal.",
        "confidence": confidence(),
    },
    {  # Round 1 Critic
        "verdicts": [],
        "new_challenges": [
            {
                "target": "S1",
                "severity": "blocking",
                "challenge": "What happens when the contact leaves?",
                "scenario": "A delegate changes ministry mid-mission.",
                "resolution_hint": "Define a reassignment rule.",
            }
        ],
        "message": "One blocking challenge.",
        "satisfied": False,
        "confidence": confidence(),
    },
    {  # Round 2 Proposer
        "responses": [
            {
                "challenge_id": "C1",
                "action": "revise",
                "argument": "A reassignment rule keeps the record current when contacts move.",
                "replacement": "Track the assigned contact per country with a reassignment rule",
            }
        ],
        "new_items": [],
        "message": "Revised S1.",
        "confidence": confidence(),
    },
    {  # Round 2 Critic
        "verdicts": [{"challenge_id": "C1", "action": "resolve", "note": "Addressed."}],
        "new_challenges": [],
        "message": "Satisfied.",
        "satisfied": True,
        "confidence": confidence(),
    },
    {  # Summarizer
        "summary": "Agreed a contact-tracking scope with a reassignment rule.",
        "key_tensions": [],
        "open_questions": [],
    },
]


def test_two_round_deliberation_ends_satisfied():
    sink = RecordingSink()
    service = DeliberationService(ScriptedLlm(SCRIPT), StaticPrompts(), [sink], EngineConfig())
    document = service.run("Track the right contact per country.", "Government CRM.")

    assert document.termination_reason == "satisfied"
    assert document.rounds == 2
    assert document.scope_in[0].text.endswith("with a reassignment rule")
    assert document.scope_in[0].provenance.revisions  # the revision is recorded
    assert document.assumptions[0].fate == "accepted"
    assert sink.events[0].type == "deliberation_started"
    assert sink.events[-1].type == "decision_ready"
    assert "terminated" in [e.type for e in sink.events]
