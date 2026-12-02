"""File sinks for a run's own folder: the JSON-lines trace of every event,
and the Decision Document as validated JSON and Markdown once it is ready."""

from pathlib import Path

from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import DecisionReady, Event
from deliberation.infrastructure.markdown import render_decision_markdown

TRACE = "trace.jsonl"
DECISION_JSON = "decision.json"
DECISION_MARKDOWN = "decision.md"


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
