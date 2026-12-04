"""A run's own folder: the file sinks that write it (the JSON-lines trace of
every event, and the Decision Document as validated JSON and Markdown once it
is ready), the readers that find and replay it, and the run's grade once the
viewer has graded it.

Local runs live in ``runs/``; committed sample runs in ``runs/samples/``. A
run's ID is its folder name.
"""

import json
import re
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import TypeAdapter

from deliberation.application.evaluation import FinishedRun
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.evaluation import RunGrade
from deliberation.domain.events import FINAL_EVENT_TYPES, DecisionReady, Event
from deliberation.infrastructure.markdown import render_decision_markdown

# Reads one trace line back into its event.
_EVENT: TypeAdapter[Event] = TypeAdapter(Event)

TRACE = "trace.jsonl"
DECISION_JSON = "decision.json"
DECISION_MARKDOWN = "decision.md"
GRADE = "grade.json"
SAMPLES = "samples"

# Exactly what new_run_folder produces, so an ID can never name a path
# outside the runs folder ("..", slashes and backslashes never match).
RUN_ID = re.compile(r"\d{8}-\d{6}-[a-z0-9]+(?:-[a-z0-9]+)*")


def new_run_folder(runs_dir: Path, request: str, now: datetime) -> Path:
    """``<runs_dir>/<date>-<time>-<first words of the request>``, e.g.
    ``runs/20261202-143012-the-crm-should-alert-us``."""
    words = re.findall(r"[a-z0-9]+", request.lower())[:5]
    slug = "-".join(words) or "request"
    return runs_dir / f"{now:%Y%m%d-%H%M%S}-{slug}"


class TraceSink:
    """Appends every event as one JSON line. Refuses to write over an
    earlier trace, so each run keeps its own folder."""

    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / TRACE
        self.path.open("x", encoding="utf-8").close()

    def emit(self, event: Event) -> None:
        with self.path.open("a", encoding="utf-8") as trace:
            trace.write(event.model_dump_json() + "\n")


class DecisionSink:
    """Writes the Decision Document, validated, as JSON and as Markdown."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def emit(self, event: Event) -> None:
        if not isinstance(event, DecisionReady):
            return
        document = DecisionDocument.model_validate(event.document)
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / DECISION_JSON).write_text(
            document.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
        (self.folder / DECISION_MARKDOWN).write_text(
            render_decision_markdown(document), encoding="utf-8"
        )


def is_run_id(text: str) -> bool:
    return len(text) <= 100 and RUN_ID.fullmatch(text) is not None


def find_run(runs_dir: Path, run_id: str) -> Path | None:
    """The folder of a sample or local run with a trace, or None. A malformed
    ID finds nothing, so this never looks outside the two run folders."""
    if not is_run_id(run_id):
        return None
    for folder in (runs_dir / SAMPLES / run_id, runs_dir / run_id):
        if (folder / TRACE).is_file():
            return folder
    return None


def is_sample(folder: Path) -> bool:
    """Whether a run folder (from find_run) is a committed sample run."""
    return folder.parent.name == SAMPLES


def trace_lines(folder: Path) -> list[str]:
    """Each event of a run's trace as the JSON line it was written as. A line
    still being written by a run in progress is left out."""
    lines = []
    for line in (folder / TRACE).read_text(encoding="utf-8").splitlines():
        try:
            json.loads(line)
        except json.JSONDecodeError:
            break
        lines.append(line)
    return lines


def read_trace(folder: Path) -> list[dict[str, Any]]:
    """Every event in a run's trace, in order."""
    return [json.loads(line) for line in trace_lines(folder)]


def read_finished_run(folder: Path) -> FinishedRun | None:
    """A run as the Eval re-grades it: its Decision Document, the models that
    debated it and its events. None if the run never reached a Decision
    Document."""
    if not (folder / DECISION_JSON).is_file():
        return None
    document = DecisionDocument.model_validate_json(
        (folder / DECISION_JSON).read_text(encoding="utf-8")
    )
    trace = read_trace(folder)
    started = next((e for e in trace if e["type"] == "deliberation_started"), {})
    return FinishedRun(
        run_id=folder.name,
        document=document,
        models=started.get("models", {}),
        events=[_EVENT.validate_python(e) for e in trace],
    )


def read_grade(folder: Path) -> RunGrade | None:
    """The run's grade, if it has been graded (see write_grade)."""
    path = folder / GRADE
    if not path.is_file():
        return None
    return RunGrade.model_validate_json(path.read_text(encoding="utf-8"))


def write_grade(folder: Path, grade: RunGrade) -> None:
    """Keep a run's grade beside its Decision Document; a new grade replaces it."""
    (folder / GRADE).write_text(grade.model_dump_json(indent=2) + "\n", encoding="utf-8")


Outcome = Literal["decision", "failed", "running", "interrupted"]


@dataclass(frozen=True)
class RunSummary:
    """A run as the runs list shows it. A trace with neither ending is
    ``running`` while its run is in progress, otherwise ``interrupted``: the
    server stopped before the run ended."""

    id: str
    sample: bool
    request: str
    termination_reason: str | None
    rounds: int
    outcome: Outcome


def summarize_run(folder: Path, sample: bool, in_progress: bool) -> RunSummary:
    events = read_trace(folder)
    request = next((e["request"] for e in events if e["type"] == "deliberation_started"), "")
    terminated = next((e for e in events if e["type"] == "terminated"), None)
    ending = next((e["type"] for e in events if e["type"] in FINAL_EVENT_TYPES), None)
    outcome: Outcome
    if ending == "decision_ready":
        outcome = "decision"
    elif ending == "run_failed":
        outcome = "failed"
    else:
        outcome = "running" if in_progress else "interrupted"
    return RunSummary(
        id=folder.name,
        sample=sample,
        request=request,
        termination_reason=terminated["reason"] if terminated else None,
        rounds=max((e["round"] for e in events if "round" in e), default=0),
        outcome=outcome,
    )


def list_runs(runs_dir: Path, in_progress: Collection[str] = ()) -> list[RunSummary]:
    """Sample runs first, then local runs; newest first within each.
    ``in_progress`` names the runs still being deliberated."""
    summaries = []
    for folder, sample in ((runs_dir / SAMPLES, True), (runs_dir, False)):
        if not folder.is_dir():
            continue
        for run in sorted(folder.iterdir(), reverse=True):
            if is_run_id(run.name) and (run / TRACE).is_file():
                summaries.append(summarize_run(run, sample, run.name in in_progress))
    return summaries
