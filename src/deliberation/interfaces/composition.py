"""The composition root: wires the deliberation service to its adapters (SPEC,
Implementation Decisions). Both the CLI and the demo server use it."""

from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from deliberation.application.config import EngineConfig
from deliberation.application.evaluation import EvalService, FinishedRun
from deliberation.application.ports import EventSink, LlmClient, PromptRepository
from deliberation.application.service import DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.evaluation import EvalReport, Expectation, headline
from deliberation.infrastructure.console import ConsoleSink
from deliberation.infrastructure.eval_report import new_eval_folder, write_report
from deliberation.infrastructure.markdown import render_decision_markdown
from deliberation.infrastructure.run_folder import DecisionSink, TraceSink


def run_deliberation(
    *,
    request: str,
    system_context: str,
    prompts: PromptRepository,
    config: EngineConfig,
    llm: LlmClient,
    folder: Path,
    extra_sinks: Sequence[EventSink] = (),
) -> DecisionDocument:
    """Run one Deliberation, printing it to the console and writing its trace
    and Decision Document into ``folder``. Raises DeliberationError if it
    aborts; the trace then ends on the run-failed event.

    Extra sinks see each event after it is in the trace, so a reader of the
    trace is never behind them."""
    sinks: list[EventSink] = [TraceSink(folder), DecisionSink(folder), ConsoleSink()]
    sinks += extra_sinks
    service = DeliberationService(llm, prompts, sinks, config)
    return service.run(request, system_context)


def grade_runs(
    *,
    runs: Sequence[tuple[Expectation, FinishedRun]],
    prompts: PromptRepository,
    config: EngineConfig,
    llm: LlmClient,
    evals_dir: Path,
    now: datetime,
) -> tuple[Path, EvalReport]:
    """Grade finished runs, with no new debate, and write the Eval report
    into its own timestamped folder under ``evals_dir``."""
    service = EvalService(llm, prompts, config, render_decision_markdown)
    results = service.grade(runs)
    report = EvalReport(
        created=now.isoformat(timespec="seconds"),
        grader_model=config.grader.model,
        headline=headline(results),
        results=results,
    )
    folder = new_eval_folder(evals_dir, now)
    write_report(folder, report)
    return folder, report
