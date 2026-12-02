"""Grading finished Decision Documents through the LLM port, with the scripted
fake LLM (SPEC, Testing Decisions): what the Eval reports for given Grader
answers."""

from typing import Any

import pytest

from deliberation.application.config import EngineConfig, RoleConfig
from deliberation.application.evaluation import EvalService, FinishedRun
from deliberation.application.ports import LlmError
from deliberation.domain.evaluation import Expectation, headline
from deliberation.domain.events import Usage
from deliberation.infrastructure.eval_report import headline_text
from deliberation.infrastructure.markdown import render_decision_markdown
from fakes import ScriptedLlm, StaticPrompts, run_scripted
from scripts import REQUEST, SATISFIED_IN_ROUND_2

EXPECTATION = Expectation(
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


@pytest.fixture(scope="module")
def run() -> FinishedRun:
    document, _ = run_scripted(SATISFIED_IN_ROUND_2, usage=Usage(prompt_tokens=10, cost=0.5))
    return FinishedRun(
        run_id="20261202-120000-we-need-a-better-way", document=document, models=MODELS
    )


def verdict(number: int, kind: str = "surfaced") -> dict[str, Any]:
    return {"number": number, "verdict": kind, "evidence": f"quote {number}", "reason": "why"}


def grader_answer(*kinds: str, target: str = "reached") -> dict[str, Any]:
    return {
        "ambiguities": [verdict(n, k) for n, k in enumerate(kinds, start=1)],
        "target_question": {"verdict": target, "evidence": "the quote", "reason": "why"},
    }


def grade(run: FinishedRun, *script: dict[str, Any] | Exception):
    llm = ScriptedLlm(list(script), Usage(prompt_tokens=7, cost=0.01))
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)
    return service.grade([(EXPECTATION, run)])[0], llm


def test_a_run_that_surfaced_everything_and_reached_its_question(run: FinishedRun):
    result, llm = grade(run, grader_answer("surfaced", "surfaced", "surfaced"))

    assert result.status == "graded"
    assert result.run_id == run.run_id
    assert result.termination_reason == "satisfied"
    assert result.rounds == 2
    assert result.models == MODELS
    assert result.run_stats == run.document.run_stats
    assert result.grading_usage.cost == 0.01
    assert [a.ambiguity for a in result.ambiguities] == EXPECTATION.hidden_ambiguities
    assert [a.evidence for a in result.ambiguities] == ["quote 1", "quote 2", "quote 3"]
    assert result.target_verdict is not None and result.target_verdict.verdict == "reached"
    assert headline_text(headline([result])) == (
        "1/1 runs completed · 3/3 Hidden Ambiguities surfaced (0 partly, 0 missed) · "
        "1/1 Target Questions reached"
    )

    # One forced call on the Grader's own model, prompt and schema.
    (call,) = llm.calls
    assert (call.model, call.temperature) == ("grader/model", 0.0)
    assert call.system_prompt == "You are the grader."
    assert call.tool_schema["title"] == "GraderTurn"


def test_the_grader_sees_the_request_the_document_and_the_numbered_yardstick_never_the_transcript(
    run: FinishedRun,
):
    _, llm = grade(run, grader_answer("surfaced", "surfaced", "surfaced"))
    briefing = llm.calls[0].briefing

    assert REQUEST in briefing
    assert render_decision_markdown(run.document) in briefing
    assert "1. What happens when contacts change roles or leave?" in briefing
    assert "3. Can several people be the right contact for different topics?" in briefing
    assert EXPECTATION.target_question in briefing
    # A turn's message is in the transcript only, not in the Decision Document.
    assert "Three challenges on contact lifecycle and ownership." not in briefing


def test_a_mix_of_verdicts_and_the_totals_that_follow(run: FinishedRun):
    mixed, _ = grade(run, grader_answer("surfaced", "partly", "missed", target="not_reached"))
    full, _ = grade(run, grader_answer("surfaced", "surfaced", "partly"))

    totals = headline([mixed, full])
    assert (totals.surfaced, totals.partly, totals.missed, totals.ambiguities) == (3, 2, 1, 6)
    assert (totals.reached, totals.target_questions) == (1, 2)
    assert headline_text(totals) == (
        "2/2 runs completed · 3/6 Hidden Ambiguities surfaced (2 partly, 1 missed) · "
        "1/2 Target Questions reached"
    )


def test_an_invalid_answer_is_reasked_once_with_the_error(run: FinishedRun):
    result, llm = grade(
        run, {"ambiguities": "none"}, grader_answer("surfaced", "surfaced", "missed")
    )

    assert result.status == "graded"
    assert len(llm.calls) == 2
    assert "Your previous output was invalid" in llm.calls[1].briefing
    assert result.grading_usage.prompt_tokens == 14  # both calls were paid for


def test_an_answer_invalid_twice_is_a_grading_failure_never_missed(run: FinishedRun):
    result, llm = grade(run, {"ambiguities": "none"}, {"target_question": None})
    mixed, _ = grade(run, grader_answer("surfaced", "missed", "missed"))

    assert result.status == "grading_failed"
    assert result.error is not None and "invalid output twice" in result.error
    assert result.ambiguities == []
    assert len(llm.calls) == 2
    totals = headline([result, mixed])
    assert (totals.ambiguities, totals.missed, totals.target_questions) == (3, 2, 1)
    assert headline_text(totals).endswith("· 1 grading failed")
    assert totals.completed == 2


@pytest.mark.parametrize(
    ("answer", "problem"),
    [
        (
            {**grader_answer("surfaced", "surfaced"), "ambiguities": [verdict(1), verdict(2)]},
            "no verdict for Hidden Ambiguities [3]",
        ),
        (
            {
                **grader_answer(),
                "ambiguities": [verdict(1), verdict(2), verdict(2), verdict(3)],
            },
            "more than one verdict for [2]",
        ),
    ],
    ids=["missing", "duplicated"],
)
def test_a_missing_or_duplicated_verdict_is_invalid(
    run: FinishedRun, answer: dict[str, Any], problem: str
):
    result, llm = grade(run, answer, answer)

    assert result.status == "grading_failed"
    assert problem in llm.calls[1].briefing
    assert result.error is not None and problem in result.error


def test_a_failed_grading_call_is_a_grading_failure(run: FinishedRun):
    result, llm = grade(run, LlmError("OpenRouter could not be reached"))

    assert result.status == "grading_failed"
    assert result.error is not None and "could not be reached" in result.error
    assert len(llm.calls) == 1
