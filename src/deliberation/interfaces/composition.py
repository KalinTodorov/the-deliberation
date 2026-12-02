"""The composition root: wires the deliberation service to its adapters and
gives each run its own folder. The CLI uses it, and so will the demo server."""

import re
from datetime import datetime
from pathlib import Path

from deliberation.application.config import EngineConfig
from deliberation.application.ports import EventSink, LlmClient, PromptRepository
from deliberation.application.service import DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.infrastructure.console import ConsoleSink
from deliberation.infrastructure.run_folder import DecisionSink, TraceSink


def new_run_folder(runs_dir: Path, request: str, now: datetime) -> Path:
    """``runs/<date>-<time>-<first words of the request>``, e.g.
    ``runs/20261202-143012-the-crm-should-alert-us``."""
    words = re.findall(r"[a-z0-9]+", request.lower())[:5]
    slug = "-".join(words) or "request"
    return runs_dir / f"{now:%Y%m%d-%H%M%S}-{slug}"


def run_deliberation(
    *,
    request: str,
    system_context: str,
    prompts: PromptRepository,
    config: EngineConfig,
    llm: LlmClient,
    folder: Path,
    console: bool = True,
) -> DecisionDocument:
    """Run one Deliberation, writing its trace and Decision Document into
    ``folder``. Raises DeliberationError or LlmError if the run aborts; the
    trace then ends on the run-failed event."""
    sinks: list[EventSink] = [TraceSink(folder), DecisionSink(folder)]
    if console:
        sinks.append(ConsoleSink())
    service = DeliberationService(llm, prompts, sinks, config)
    return service.run(request, system_context)
