"""Test doubles for the ports. The scripted fake LLM is the main test seam
(SPEC, Testing Decisions): it returns canned tool-call arguments in order and
records every call, so tests can check what each agent was briefed with.
"""

from dataclasses import dataclass
from typing import Any

from deliberation.application.config import EngineConfig
from deliberation.application.ports import EventSink, LlmResponse
from deliberation.application.service import DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import Event, Usage
from scripts import REQUEST, SYSTEM_CONTEXT


@dataclass(frozen=True)
class LlmCall:
    model: str
    temperature: float
    system_prompt: str
    briefing: str
    tool_schema: dict[str, Any]


class ScriptedLlm:
    """Each script entry is a turn's tool arguments, or an exception the call
    raises instead (an unusable reply or a failed call)."""

    def __init__(
        self, script: list[dict[str, Any] | Exception], usage: Usage | None = None
    ) -> None:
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
        entry = self._script.pop(0)
        if isinstance(entry, Exception):
            raise entry
        return LlmResponse(arguments=entry, usage=self._usage)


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


def run_scripted(
    script: list[dict[str, Any] | Exception],
    *sinks: EventSink,
    usage: Usage | None = None,
    config: EngineConfig | None = None,
) -> tuple[DecisionDocument, ScriptedLlm]:
    """Run a whole Deliberation of the scripts' request through the LLM port.
    Raises DeliberationError if the run aborts; the sinks still saw every event."""
    llm = ScriptedLlm(script, usage)
    service = DeliberationService(llm, StaticPrompts(), list(sinks), config or EngineConfig())
    return service.run(REQUEST, SYSTEM_CONTEXT), llm
