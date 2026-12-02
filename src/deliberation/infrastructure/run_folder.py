"""Run-folder sink: each run's own folder holds its JSON-lines trace and, once
the decision is ready, the Decision Document as validated JSON and Markdown."""

from pathlib import Path

from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import DecisionReady, Event
from deliberation.infrastructure.markdown import render_decision_markdown

TRACE = "trace.jsonl"
DECISION_JSON = "decision.json"
DECISION_MARKDOWN = "decision.md"


class RunFolderSink:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        (folder / TRACE).write_text("", encoding="utf-8")

    def emit(self, event: Event) -> None:
        with (self.folder / TRACE).open("a", encoding="utf-8") as trace:
            trace.write(event.model_dump_json() + "\n")
        if isinstance(event, DecisionReady):
            document = DecisionDocument.model_validate(event.document)
            (self.folder / DECISION_JSON).write_text(
                document.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
            (self.folder / DECISION_MARKDOWN).write_text(
                render_decision_markdown(document), encoding="utf-8"
            )
