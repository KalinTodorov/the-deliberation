"""Test doubles for the ports. The scripted fake LLM is the main test seam
(SPEC, Testing Decisions): it returns canned tool-call arguments in order and
records every call, so tests can check what each agent was briefed with.
"""

from dataclasses import dataclass
from typing import Any

from deliberation.application.ports import LlmResponse
from deliberation.domain.events import Event, Usage


@dataclass(frozen=True)
class LlmCall:
    model: str
    temperature: float
    system_prompt: str
    briefing: str
    tool_schema: dict[str, Any]


class ScriptedLlm:
    def __init__(self, script: list[dict[str, Any]], usage: Usage | None = None) -> None:
        self._script = list(script)
        self._usage = usage or Usage()
        self.calls: list[LlmCall] = []

    def complete(
        self,
        *,
        model: str,
        temperature: float,
        system_prompt: str,
        briefing: str,
        tool_schema: dict[str, Any],
    ) -> LlmResponse:
        self.calls.append(LlmCall(model, temperature, system_prompt, briefing, tool_schema))
        if not self._script:
            raise AssertionError(f"script exhausted after {len(self.calls) - 1} calls")
        return LlmResponse(arguments=self._script.pop(0), usage=self._usage)


class RecordingSink:
    def __init__(self) -> None:
        self.events: list[Event] = []

    def emit(self, event: Event) -> None:
        self.events.append(event)

    @property
    def types(self) -> list[str]:
        return [e.type for e in self.events]


class StaticPrompts:
    def get(self, role: str) -> str:
        return f"You are the {role}."
