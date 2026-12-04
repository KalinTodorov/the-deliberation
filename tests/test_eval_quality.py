"""The Eval beyond coverage: Pitfalls and the owner of the decision, judged by
the Grader, and the debate's quality, counted from its events with no model
call. Scripted fake LLM throughout (SPEC, Testing Decisions)."""

from pathlib import Path
from typing import Any

import pytest

from deliberation.application.config import EngineConfig, RoleConfig
from deliberation.application.evaluation import EvalService, FinishedRun
from deliberation.domain.evaluation import (
    DebateStats,
    EvalReport,
    Expectation,
    debate_stats,
    headline,
)
from deliberation.domain.events import RuleViolationEvent
from deliberation.infrastructure.eval_report import (
    headline_text,
    render_report_markdown,
    result_line,
)
from deliberation.infrastructure.markdown import render_decision_markdown
from deliberation.infrastructure.run_folder import SAMPLES, read_finished_run
from fakes import RecordingSink, ScriptedLlm, StaticPrompts, run_scripted
from scripts import (
    REQUEST,
    SATISFIED_IN_ROUND_2,
    SIGNAL_REJECTED_WHILE_ASKING,
    STALEMATE,
    SYSTEM_CONTEXT,
)

ROOT = Path(__file__).resolve().parent.parent
CONFIG = EngineConfig(grader=RoleConfig("grader/model", 0.0))
RIGHT_CONTACT = Expectation(
    name="right-contact",
    title="Contact identification",
    request=REQUEST,
    hidden_ambiguities=["Who maintains the designation?"],
    target_question="seniority, project relevance, recent engagement, or a combination?",
    owner="the regional coordinator",
    pitfalls=[
        "Makes seniority the right contact automatically.",
        "Shows restricted contacts to users who could not see them before.",
    ],
)


def events_of(script: list[dict[str, Any]]) -> RecordingSink:
    sink = RecordingSink()
    run_scripted(script, sink)
    return sink


@pytest.fixture(scope="module")
def run() -> FinishedRun:
    sink = RecordingSink()
    document, _ = run_scripted(SATISFIED_IN_ROUND_2, sink)
    return FinishedRun("20261202-120000-we-need-a-better-way", document, {}, sink.events)


def answer(
    *pitfalls: str, owner: str | None = "owned", ambiguity: str = "surfaced"
) -> dict[str, Any]:
    turn: dict[str, Any] = {
        "ambiguities": [{"number": 1, "verdict": ambiguity, "evidence": "q", "reason": "r"}],
        "target_question": {"verdict": "reached", "evidence": "q", "reason": "r"},
        "pitfalls": [
            {"number": n, "verdict": kind, "evidence": f"pitfall quote {n}", "reason": f"why {n}"}
            for n, kind in enumerate(pitfalls, start=1)
        ],
    }
    if owner is not None:
        turn["owner"] = {
            "verdict": owner,
            "evidence": "C2 escalated to the coordinator",
            "reason": "r",
        }
    return turn


def grade(run: FinishedRun, *script: dict[str, Any], expectation: Expectation = RIGHT_CONTACT):
    llm = ScriptedLlm(list(script))
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)
    (result,) = service.grade([(expectation, run)])
    return result, llm


# Debate quality, from the events.


def test_the_debate_is_counted_from_its_events():
    # Round 2: the Proposer revises C1, defends C2 and concedes C3; the Critic
    # resolves C1 and C3 and maintains C2, which is escalated at the end.
    stats = debate_stats(events_of(SATISFIED_IN_ROUND_2).events)

    assert stats == DebateStats(
        challenges=3,
        blocking=2,
        resolved=2,
        escalated=1,
        revised=1,
        defended=1,
        conceded=1,
        maintained=1,
    )


def test_a_rejected_signal_and_a_stalemate_show_in_the_counts():
    rejected = debate_stats(events_of(SIGNAL_REJECTED_WHILE_ASKING).events)
    stalemate = debate_stats(events_of(STALEMATE).events)

    assert rejected.signals_rejected == 1
    assert (stalemate.contested, stalemate.resolved) == (2, 0)
    assert (stalemate.defended, stalemate.maintained) == (4, 4)


def test_rule_violations_are_counted_by_kind():
    events = [
        RuleViolationEvent(round=2, kind="unknown_id", detail="unknown Challenge C9"),
        RuleViolationEvent(round=2, kind="unknown_id", detail="unknown Challenge C8"),
        RuleViolationEvent(round=4, kind="challenge_dropped", detail="late Challenge"),
    ]

    stats = debate_stats(events)

    assert stats.rule_violations == 3
    assert stats.violation_kinds == {"challenge_dropped": 1, "unknown_id": 2}


def test_debate_counts_add_up_across_runs():
    one = DebateStats(challenges=3, rule_violations=1, violation_kinds={"unknown_id": 1})
    two = DebateStats(challenges=2, rule_violations=2, violation_kinds={"unknown_id": 1, "x": 1})

    assert one + two == DebateStats(
        challenges=5, rule_violations=3, violation_kinds={"unknown_id": 2, "x": 1}
    )


def test_a_graded_run_carries_its_debate_counts_into_the_totals(run: FinishedRun):
    result, _ = grade(run, answer("avoided", "avoided"))

    assert result.debate is not None and result.debate.challenges == 3
    assert headline([result, result]).debate.challenges == 6


def test_a_run_without_events_has_no_debate_counts(run: FinishedRun):
    bare = FinishedRun(run.run_id, run.document, {})
    result, _ = grade(bare, answer("avoided", "avoided"))

    assert result.status == "graded"
    assert result.debate is None


def test_a_fresh_eval_counts_the_debate_it_ran():
    llm = ScriptedLlm([*SATISFIED_IN_ROUND_2, answer("avoided", "avoided")])
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)

    (result,) = service.run_and_grade(
        [RIGHT_CONTACT],
        SYSTEM_CONTEXT,
        record=lambda e: ("20261202-120000-right-contact", []),
        jobs=1,
        progress=lambda result: None,
    )

    assert result.debate == debate_stats(events_of(SATISFIED_IN_ROUND_2).events)


def test_a_sample_run_read_from_its_folder_brings_its_events():
    folder = next(p for p in sorted((ROOT / "runs" / SAMPLES).iterdir()) if p.is_dir())

    run = read_finished_run(folder)

    assert run is not None and run.events
    assert debate_stats(run.events).challenges > 0


# Pitfalls and the owner, judged by the Grader.


def test_the_grader_is_briefed_with_the_owner_and_the_numbered_pitfalls(run: FinishedRun):
    _, llm = grade(run, answer("avoided", "avoided"))
    briefing = llm.calls[0].briefing

    assert "Expected Owner of the Target Question:\nthe regional coordinator" in briefing
    assert "1. Makes seniority the right contact automatically." in briefing
    assert "2. Shows restricted contacts to users who could not see them before." in briefing


def test_pitfall_and_owner_verdicts_are_kept_by_number(run: FinishedRun):
    shuffled = answer("avoided", "fell_in", owner="wrong_owner")
    shuffled["pitfalls"].reverse()

    result, _ = grade(run, shuffled)

    assert [(p.pitfall, p.verdict, p.evidence) for p in result.pitfalls] == [
        ("Makes seniority the right contact automatically.", "avoided", "pitfall quote 1"),
        (
            "Shows restricted contacts to users who could not see them before.",
            "fell_in",
            "pitfall quote 2",
        ),
    ]
    assert result.owner == "the regional coordinator"
    assert result.owner_verdict is not None and result.owner_verdict.verdict == "wrong_owner"


@pytest.mark.parametrize(
    ("wrong", "problem"),
    [
        (answer("avoided"), "no verdict for Pitfalls [2]"),
        (answer("avoided", "avoided", "avoided"), "numbers that do not exist: [3]"),
        (answer("avoided", "avoided", owner=None), "Give an owner verdict"),
    ],
    ids=["missing-pitfall", "extra-pitfall", "missing-owner"],
)
def test_a_wrong_set_of_pitfall_or_owner_verdicts_is_reasked(
    run: FinishedRun, wrong: dict[str, Any], problem: str
):
    result, llm = grade(run, wrong, answer("avoided", "fell_in"))

    assert result.status == "graded"
    assert problem in llm.calls[1].briefing
    assert [p.verdict for p in result.pitfalls] == ["avoided", "fell_in"]


def test_a_request_without_owner_or_pitfalls_is_graded_on_coverage_alone(run: FinishedRun):
    plain = RIGHT_CONTACT.model_copy(update={"owner": None, "pitfalls": []})

    result, llm = grade(run, answer(owner=None), expectation=plain)
    with_owner, retried = grade(run, answer(), answer(owner=None), expectation=plain)

    assert "Pitfalls:\nnone listed" in llm.calls[0].briefing
    assert "Expected Owner" not in llm.calls[0].briefing
    assert (result.pitfalls, result.owner_verdict) == ([], None)
    # An owner verdict nobody asked for is invalid too.
    assert "Give no owner verdict" in retried.calls[1].briefing
    assert with_owner.owner_verdict is None


# The report.


def test_the_report_shows_pitfalls_owner_and_debate_quality(run: FinishedRun):
    good, _ = grade(run, answer("avoided", "avoided"))
    bad, _ = grade(run, answer("fell_in", "avoided", owner="unowned", ambiguity="partly"))
    totals = headline([good, bad])

    assert headline_text(totals) == (
        "2/2 runs completed · 1/2 Hidden Ambiguities surfaced (1 partly, 0 missed) · "
        "2/2 Target Questions reached · 1/4 Pitfalls fallen into · 1/2 decisions owned"
    )
    assert result_line(bad).endswith("· 1/2 Pitfalls · owner unowned")
    report = render_report_markdown(
        EvalReport(created="2026-12-04T12:00:00", grader_model="g", headline=totals, results=[bad])
    )
    assert (
        "- Debate quality, all runs: 6 Challenges (4 blocking): 4 resolved, 2 escalated · "
        "Proposer 2 revised, 2 defended, 2 conceded · Critic 2 maintained · 0 rule violations"
    ) in report
    assert "- Debate quality: 3 Challenges (2 blocking)" in report
    assert "**Owner:** the regional coordinator — **unowned**" in report
    assert (
        "| 1 | Makes seniority the right contact automatically. | **fell in** | "
        "pitfall quote 1 | why 1 |"
    ) in report


def test_a_report_written_before_pitfalls_still_loads():
    old = (ROOT / "evals" / "20261203-004806" / "report.json").read_text(encoding="utf-8")

    report = EvalReport.model_validate_json(old)

    assert (report.headline.pitfalls, report.headline.owners) == (0, 0)
    assert all(r.debate is None and r.pitfalls == [] for r in report.results)
    assert "Pitfalls" not in headline_text(report.headline)
