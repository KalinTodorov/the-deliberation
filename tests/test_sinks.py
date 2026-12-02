"""The event sinks, fed by a real scripted Deliberation (ticket 02)."""

import io
from pathlib import Path

from pydantic import TypeAdapter

from deliberation.application.config import EngineConfig
from deliberation.application.ports import EventSink
from deliberation.application.service import DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import Event
from deliberation.infrastructure.console import ConsoleSink
from deliberation.infrastructure.run_folder import RunFolderSink
from fakes import RecordingSink, ScriptedLlm, StaticPrompts
from scripts import REQUEST, SATISFIED_IN_ROUND_2, SYSTEM_CONTEXT


def run_into(sink: EventSink) -> DecisionDocument:
    service = DeliberationService(
        ScriptedLlm(SATISFIED_IN_ROUND_2), StaticPrompts(), [sink], EngineConfig()
    )
    return service.run(REQUEST, SYSTEM_CONTEXT)


def test_console_prints_each_round_as_it_happens():
    stream = io.StringIO()
    run_into(ConsoleSink(stream))
    output = stream.getvalue()

    expected_in_order = [
        "Round 1",
        "Proposer: Opening proposal: a primary contact per country and ministry.",
        "new S1, new X1, new A1, new A2, new A3, new SC1",
        "Confidence 0.70 (concrete opening scope)",
        "Critic: Three challenges on contact lifecycle and ownership.",
        "new C1, new C2, new C3",
        "Disagreement Score 5",
        "Confidence gap: Critic Confidence 0.80",
        "Round 2",
        "revise C1, defend C2, concede C3",
        "resolve C1, maintain C2, resolve C3",
        "Disagreement Score 1 (-4)",
        "Terminated: satisfied",
        "Decision Document ready",
    ]
    assert_in_order(output, expected_in_order)


def assert_in_order(text: str, fragments: list[str]) -> None:
    positions = [text.find(fragment) for fragment in fragments]
    assert -1 not in positions, dict(zip(fragments, positions, strict=True))
    assert positions == sorted(positions)


def test_run_folder_holds_the_trace_and_the_decision_as_json_and_markdown(tmp_path: Path):
    folder = tmp_path / "runs" / "first"
    recorder = RecordingSink()
    document = DeliberationService(
        ScriptedLlm(SATISFIED_IN_ROUND_2),
        StaticPrompts(),
        [recorder, RunFolderSink(folder)],
        EngineConfig(),
    ).run(REQUEST, SYSTEM_CONTEXT)

    assert sorted(p.name for p in folder.iterdir()) == [
        "decision.json",
        "decision.md",
        "trace.jsonl",
    ]

    adapter: TypeAdapter[Event] = TypeAdapter(Event)
    lines = (folder / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert [adapter.validate_json(line) for line in lines] == recorder.events

    saved = DecisionDocument.model_validate_json(
        (folder / "decision.json").read_text(encoding="utf-8")
    )
    assert saved == document

    markdown = (folder / "decision.md").read_text(encoding="utf-8")
    assert_in_order(
        markdown,
        [
            "# Decision Document",
            REQUEST,
            "Termination Reason: satisfied",
            "Rounds: 2",
            "## Summary",
            "Agreed a primary-contact scope with a reassignment rule.",
            "## Scope",
            "### In scope",
            "**S1**",
            "proposed in Round 1; challenged by C1; revised in Round 2",
            "### Out of scope",
            "**X1** Automatic discovery of contacts from email",
            "## Assumptions",
            "**A1** Each ministry has exactly one primary contact (withdrawn)",
            "**A2** Regional coordinators maintain the records (escalated)",
            "**A3** Contact records are visible to all project teams (accepted)",
            "## Success Criteria",
            "**SC1** A coordinator finds the contact in 10 seconds",
            "## Rejected",
            "**A1** Each ministry has exactly one primary contact — Conceded to C3",
            "## Open Questions",
            "**C2** (minor) Who backs up a coordinator on leave?",
            "Why it matters: One coordinator covers twelve countries.",
            "Suggested deciding role: the product owner",
            "## Key Tensions",
            "Ministries often have several equally important contacts.",
            "## Trajectory",
            "| 1 | 5 | - |",
            "| 2 | 1 | -4 |",
            "## Confidence Gaps",
            "Critic Confidence 0.80",
            "## Run Stats",
        ],
    )
