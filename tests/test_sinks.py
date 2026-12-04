"""The event sinks, fed by a real scripted Deliberation (ticket 02)."""

import io
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import Event
from deliberation.infrastructure.console import ConsoleSink
from deliberation.infrastructure.run_folder import DecisionSink, TraceSink
from fakes import RecordingSink, run_scripted
from scripts import REQUEST, SATISFIED_IN_ROUND_2


def test_console_prints_each_round_as_it_happens():
    stream = io.StringIO()
    run_scripted(SATISFIED_IN_ROUND_2, ConsoleSink(stream))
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
    document, _ = run_scripted(
        SATISFIED_IN_ROUND_2, recorder, TraceSink(folder), DecisionSink(folder)
    )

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
            "# Primary contact per country and ministry",
            REQUEST,
            "| **Outcome** | Agreed: 1 decision for a named owner |",
            "2 Rounds between Proposer and Critic",
            "## 1. Executive summary",
            "Agreed a primary-contact scope with a reassignment rule.",
            "1. One primary contact per country and ministry (S1).",
            "## 2. Decisions required",
            "### 2.1 C2 · Minor",
            "**Decision needed.** Who backs up a coordinator on leave?",
            "**Owner.** The product owner",
            "**Why it matters.** One coordinator covers twelve countries.",
            "## 3. Agreed scope",
            "### 3.1 In scope",
            "**S1**",
            "_Round 1; challenged by C1; revised in Round 2_",
            "**S2**",
            "_Round 2; answers C2_",
            "### 3.2 Out of scope",
            "**X1** Automatic discovery of contacts from email",
            "## 4. Assumptions",
            "| **A1** | Each ministry has exactly one primary contact | Withdrawn |",
            "| **A2** | Regional coordinators maintain the records "
            "| Escalated to a decision owner |",
            "| **A3** | Contact records are visible to all project teams | Accepted |",
            "## 5. Success criteria",
            "**SC1** A coordinator finds the contact in 10 seconds",
            "## 6. Rejected during the Deliberation",
            "**A1** Each ministry has exactly one primary contact",
            "_Conceded to C3",
            "## 7. Key tensions and how they ended",
            "### C3 against A1",
            "> **Critic:** Ministries often have several equally important contacts.",
            "**Outcome.** Resolved: the Proposer conceded; A1 withdrawn.",
            "## 8. Notes for the delivery team",
            "- S1 does not say which date counts as last confirmed.",
            "## Appendix A. Deliberation record",
            "**Ending.** Satisfied:",
            "| 1 | 5 | - |",
            "| 2 | 1 | -4 |",
            "Critic Confidence 0.80",
            "## Appendix B. Run details",
        ],
    )


def test_a_trace_is_never_written_over_an_earlier_one(tmp_path: Path):
    TraceSink(tmp_path)
    with pytest.raises(FileExistsError):
        TraceSink(tmp_path)
