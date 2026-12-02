"""Grading finished Decision Documents through the LLM port, with the scripted
fake LLM (SPEC, Testing Decisions): what the Eval reports for given Grader
answers.

The run graded here is a real Deliberation of the scripts' request
(SATISFIED_IN_ROUND_2), so the Grader is briefed with a real Decision
Document."""

from typing import Any

import pytest

from deliberation.application.config import EngineConfig, RoleConfig
from deliberation.application.evaluation import EvalService, FinishedRun
from deliberation.application.ports import InvalidOutputError, LlmError
from deliberation.domain.evaluation import Expectation, RequestResult, headline
from deliberation.domain.events import Usage
from deliberation.infrastructure.eval_report import headline_text
from deliberation.infrastructure.markdown import render_decision_markdown
from fakes import ScriptedLlm, StaticPrompts, run_scripted
from scripts import REQUEST, SATISFIED_IN_ROUND_2

RIGHT_CONTACT = Expectation(
    name="right-contact",
    title="Contact identification",
    request=REQUEST,
    hidden_ambiguities=[
        "What happens when contacts change roles or leave?",
        "Who maintains the designation?",
        "Can several people be the right contact for different topics?",
    ],
    target_question="seniority, project relevance, recent engagement, or a combination?",
)
MODELS = {"proposer": "p/model", "critic": "c/model", "summarizer": "s/model"}
CONFIG = EngineConfig(grader=RoleConfig("grader/model", 0.0))
GRADING_USAGE = Usage(prompt_tokens=700, completion_tokens=90, cost=0.01)


@pytest.fixture(scope="module")
def run() -> FinishedRun:
    # Five debate calls (two Rounds of two turns, then the Summarizer).
    document, _ = run_scripted(
        SATISFIED_IN_ROUND_2, usage=Usage(prompt_tokens=100, completion_tokens=20, cost=0.5)
    )
    return FinishedRun(
        run_id="20261202-120000-we-need-a-better-way", document=document, models=MODELS
    )


def verdict(number: int, kind: str = "surfaced", reason: str = "dealt with") -> dict[str, Any]:
    return {"number": number, "verdict": kind, "evidence": f"quote {number}", "reason": reason}


def answer(*kinds: str, target: str = "reached") -> dict[str, Any]:
    """A Grader answer with one verdict per kind, numbered from 1."""
    return {
        "ambiguities": [verdict(n, k) for n, k in enumerate(kinds, start=1)],
        "target_question": {"verdict": target, "evidence": "S1 primary contact", "reason": "r"},
    }


def grade(
    run: FinishedRun, *script: dict[str, Any] | Exception
) -> tuple[RequestResult, ScriptedLlm]:
    llm = ScriptedLlm(list(script), GRADING_USAGE)
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)
    (result,) = service.grade([(RIGHT_CONTACT, run)])
    return result, llm


# A graded run.


def test_a_run_that_surfaced_everything_and_reached_its_question(run: FinishedRun):
    result, _ = grade(run, answer("surfaced", "surfaced", "surfaced"))

    assert result.status == "graded"
    assert result.error is None
    assert (result.name, result.title) == ("right-contact", "Contact identification")
    assert result.run_id == "20261202-120000-we-need-a-better-way"
    assert (result.termination_reason, result.rounds) == ("satisfied", 2)
    assert result.models == MODELS
    assert result.run_stats.prompt_tokens == 500
    assert result.run_stats.completion_tokens == 100
    assert result.run_stats.cost == pytest.approx(2.5)
    assert result.grading_usage.prompt_tokens == 700
    assert result.grading_usage.cost == pytest.approx(0.01)
    assert [(a.ambiguity, a.verdict, a.evidence) for a in result.ambiguities] == [
        ("What happens when contacts change roles or leave?", "surfaced", "quote 1"),
        ("Who maintains the designation?", "surfaced", "quote 2"),
        ("Can several people be the right contact for different topics?", "surfaced", "quote 3"),
    ]
    assert result.target_question == RIGHT_CONTACT.target_question
    assert result.target_verdict is not None
    assert (result.target_verdict.verdict, result.target_verdict.evidence) == (
        "reached",
        "S1 primary contact",
    )
    assert headline_text(headline([result])) == (
        "1/1 runs completed · 3/3 Hidden Ambiguities surfaced (0 partly, 0 missed) · "
        "1/1 Target Questions reached"
    )


def test_the_grader_is_one_forced_call_on_its_own_model_and_prompt(run: FinishedRun):
    _, llm = grade(run, answer("surfaced", "surfaced", "surfaced"))

    (call,) = llm.calls
    assert (call.model, call.temperature) == ("grader/model", 0.0)
    assert call.system_prompt == "You are the grader."
    assert call.tool_schema["title"] == "GraderTurn"


def test_the_grader_sees_the_request_the_document_and_the_numbered_yardstick(
    run: FinishedRun,
):
    _, llm = grade(run, answer("surfaced", "surfaced", "surfaced"))
    briefing = llm.calls[0].briefing

    assert REQUEST in briefing
    # Every part of the Decision Document, as its reader gets it.
    assert render_decision_markdown(run.document) in briefing
    assert "Record one primary contact per country and ministry" in briefing  # scope
    assert "Who backs up a coordinator on leave?" in briefing  # an Open Question
    assert "Conceded to C3" in briefing  # a rejected item
    # The yardstick, numbered as the verdicts must be.
    assert "1. What happens when contacts change roles or leave?" in briefing
    assert "2. Who maintains the designation?" in briefing
    assert "3. Can several people be the right contact for different topics?" in briefing
    assert RIGHT_CONTACT.target_question in briefing


def test_the_grader_never_sees_the_transcript(run: FinishedRun):
    _, llm = grade(run, answer("surfaced", "surfaced", "surfaced"))
    briefing = llm.calls[0].briefing

    # The agents' messages are in the transcript only, not in the Decision Document.
    assert "Opening proposal: a primary contact per country and ministry." not in briefing
    assert "Three challenges on contact lifecycle and ownership." not in briefing
    assert "Round 1 Proposer:" not in briefing


def test_a_mix_of_verdicts_and_the_totals_that_follow(run: FinishedRun):
    mixed, _ = grade(run, answer("surfaced", "partly", "missed", target="not_reached"))
    full, _ = grade(run, answer("surfaced", "surfaced", "partly"))

    assert [a.verdict for a in mixed.ambiguities] == ["surfaced", "partly", "missed"]
    assert mixed.target_verdict is not None and mixed.target_verdict.verdict == "not_reached"
    totals = headline([mixed, full])
    assert (totals.surfaced, totals.partly, totals.missed, totals.ambiguities) == (3, 2, 1, 6)
    assert (totals.reached, totals.target_questions) == (1, 2)
    assert headline_text(totals) == (
        "2/2 runs completed · 3/6 Hidden Ambiguities surfaced (2 partly, 1 missed) · "
        "1/2 Target Questions reached"
    )


def test_verdicts_are_matched_to_hidden_ambiguities_by_number_not_order(run: FinishedRun):
    shuffled = {
        "ambiguities": [
            verdict(3, "missed", reason="Nothing on several contacts per topic."),
            verdict(1, "surfaced"),
            verdict(2, "partly"),
        ],
        "target_question": answer()["target_question"],
    }
    result, _ = grade(run, shuffled)

    assert [(a.ambiguity, a.verdict) for a in result.ambiguities] == [
        ("What happens when contacts change roles or leave?", "surfaced"),
        ("Who maintains the designation?", "partly"),
        ("Can several people be the right contact for different topics?", "missed"),
    ]
    # A missed verdict says what the document lacked (SPEC user story 16).
    assert result.ambiguities[2].reason == "Nothing on several contacts per topic."


def test_several_runs_are_each_graded_against_their_own_request(run: FinishedRun):
    other = RIGHT_CONTACT.model_copy(
        update={
            "name": "goes-cold",
            "title": "Relationship health",
            "hidden_ambiguities": ['"Cold" has no measurable definition.'],
            "target_question": "frequency, qualitative assessment, or a combination?",
        }
    )
    llm = ScriptedLlm([answer("surfaced", "surfaced", "missed"), answer("partly")])
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)

    first, second = service.grade([(RIGHT_CONTACT, run), (other, run)])

    assert (first.name, second.name) == ("right-contact", "goes-cold")
    assert "3. Can several people" in llm.calls[0].briefing
    assert '1. "Cold" has no measurable definition.' in llm.calls[1].briefing
    assert "Who maintains the designation?" not in llm.calls[1].briefing
    assert [a.verdict for a in second.ambiguities] == ["partly"]
    assert headline([first, second]).ambiguities == 4


# Invalid answers: re-asked once, then a grading failure, never "missed".


def test_an_answer_that_fails_its_schema_is_reasked_once_with_the_error(run: FinishedRun):
    result, llm = grade(run, {"ambiguities": "none"}, answer("surfaced", "surfaced", "missed"))

    assert result.status == "graded"
    first, retry = llm.calls
    assert retry.briefing.startswith(first.briefing)
    assert "Your previous output was invalid" in retry.briefing
    assert "target_question" in retry.briefing  # the validation error names the missing field
    assert result.grading_usage.prompt_tokens == 1400  # both calls were paid for


def test_an_unusable_reply_is_reasked_and_its_cost_still_counted(run: FinishedRun):
    no_tool_call = InvalidOutputError(
        "grader/model did not call the tool GraderTurn", GRADING_USAGE
    )
    result, llm = grade(run, no_tool_call, answer("surfaced", "surfaced", "surfaced"))

    assert result.status == "graded"
    assert "did not call the tool GraderTurn" in llm.calls[1].briefing
    assert result.grading_usage.cost == pytest.approx(0.02)


def test_an_answer_invalid_twice_is_a_grading_failure_never_missed(run: FinishedRun):
    failed, llm = grade(run, {"ambiguities": "none"}, {"target_question": None})
    mixed, _ = grade(run, answer("surfaced", "missed", "missed"))

    assert len(llm.calls) == 2
    assert failed.status == "grading_failed"
    assert failed.error is not None and "invalid output twice" in failed.error
    assert failed.ambiguities == []
    assert failed.target_verdict is None
    # Still reported with its run, so it can be opened and re-graded.
    assert (failed.run_id, failed.termination_reason, failed.rounds) == (
        mixed.run_id,
        "satisfied",
        2,
    )
    assert failed.grading_usage.prompt_tokens == 1400

    totals = headline([failed, mixed])
    assert (totals.completed, totals.grading_failures) == (2, 1)
    assert (totals.ambiguities, totals.missed, totals.target_questions) == (3, 2, 1)
    assert headline_text(totals) == (
        "2/2 runs completed · 1/3 Hidden Ambiguities surfaced (0 partly, 2 missed) · "
        "1/1 Target Questions reached · 1 grading failed"
    )


WRONG_VERDICTS = pytest.mark.parametrize(
    ("verdicts", "problem"),
    [
        ([verdict(1), verdict(2)], "no verdict for Hidden Ambiguities [3]"),
        ([verdict(1), verdict(2), verdict(2), verdict(3)], "more than one verdict for [2]"),
        ([verdict(1), verdict(2), verdict(3), verdict(4)], "numbers that do not exist: [4]"),
        ([verdict(0), verdict(1), verdict(2)], "numbers that do not exist: [0]"),
    ],
    ids=["missing", "duplicated", "unknown", "zero-based"],
)


@WRONG_VERDICTS
def test_anything_but_one_verdict_per_hidden_ambiguity_is_invalid(
    run: FinishedRun, verdicts: list[dict[str, Any]], problem: str
):
    wrong = {**answer(), "ambiguities": verdicts}
    result, llm = grade(run, wrong, wrong)

    assert result.status == "grading_failed"
    assert problem in llm.calls[1].briefing
    assert result.error is not None and problem in result.error


@WRONG_VERDICTS
def test_a_wrong_set_of_verdicts_corrected_on_the_retry_is_graded(
    run: FinishedRun, verdicts: list[dict[str, Any]], problem: str
):
    wrong = {**answer(), "ambiguities": verdicts}
    result, llm = grade(run, wrong, answer("surfaced", "partly", "missed"))

    assert result.status == "graded"
    assert problem in llm.calls[1].briefing
    assert [a.verdict for a in result.ambiguities] == ["surfaced", "partly", "missed"]


def test_a_failed_grading_call_is_a_grading_failure_without_a_retry(run: FinishedRun):
    result, llm = grade(run, LlmError("OpenRouter could not be reached"))

    assert len(llm.calls) == 1
    assert result.status == "grading_failed"
    assert result.error is not None and "could not be reached" in result.error
    assert headline([result]).ambiguities == 0
