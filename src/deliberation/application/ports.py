"""Ports: the boundaries the application depends on, implemented by
infrastructure adapters. The LLM port is the main test seam (SPEC).
"""

from dataclasses import dataclass, field
from typing import Any, Protocol

from deliberation.domain.events import Event, Usage


@dataclass(frozen=True)
class LlmResponse:
    arguments: dict[str, Any]
    usage: Usage = field(default_factory=Usage)


class LlmError(Exception):
    """A model call failed: the gateway refused it, or the reply carried no
    usable tool call. The run cannot continue."""


class LlmClient(Protocol):
    def complete(
        self,
        *,
        model: str,
        temperature: float,
        system_prompt: str,
        briefing: str,
        tool_schema: dict[str, Any],
    ) -> LlmResponse:
        """Force a tool call on the given model and return its arguments plus usage."""
        ...


class EventSink(Protocol):
    def emit(self, event: Event) -> None: ...


class PromptRepository(Protocol):
    def get(self, role: str) -> str:
        """Return the static system prompt for a role."""
        ...
