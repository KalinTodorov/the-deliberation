"""The composition root: wires the deliberation service to its adapters (SPEC,
Implementation Decisions). The CLI uses it, and so will the demo server."""

from pathlib import Path

from deliberation.application.config import EngineConfig
from deliberation.application.ports import EventSink, LlmClient, PromptRepository
from deliberation.application.service import DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.infrastructure.console import ConsoleSink
from deliberation.infrastructure.run_folder import DecisionSink, TraceSink


def run_deliberation(
    *,
    request: str,
    system_context: str,
    prompts: PromptRepository,
    config: EngineConfig,
    llm: LlmClient,
    folder: Path,
) -> DecisionDocument:
    """Run one Deliberation, printing it to the console and writing its trace
    and Decision Document into ``folder``. Raises DeliberationError if it
    aborts; the trace then ends on the run-failed event."""
    sinks: list[EventSink] = [TraceSink(folder), DecisionSink(folder), ConsoleSink()]
    service = DeliberationService(llm, prompts, sinks, config)
    return service.run(request, system_context)
