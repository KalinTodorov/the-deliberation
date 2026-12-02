"""Running and grading fresh Deliberations through the LLM port, with the
scripted fake LLM (SPEC, Testing Decisions): what the Eval reports when each
example request is deliberated anew, then graded."""

import threading
from collections.abc import Sequence
from typing import Any

import pytest

from deliberation.application.config import EngineConfig, RoleConfig
from deliberation.application.evaluation import EvalService
from deliberation.application.ports import EventSink, LlmError, LlmResponse
from deliberation.domain.evaluation import Expectation, RequestResult, headline
from deliberation.domain.events import Usage
from deliberation.infrastructure.eval_report import headline_text
from deliberation.infrastructure.markdown import render_decision_markdown
from fakes import RecordingSink, ScriptedLlm, StaticPrompts
from scripts import REQUEST, SATISFIED_IN_ROUND_2, SYSTEM_CONTEXT

RIGHT_CONTACT = Expectation(
    name="right-contact",
    title="Contact identification",
    request=REQUEST,
    hidden_ambiguities=["Who maintains the designation?", "What if a contact leaves?"],
    target_question="seniority, project relevance, recent engagement, or a combination?",
)
CONFIG = EngineConfig(
    proposer=RoleConfig("p/model", 0.7),
    critic=RoleConfig("c/model", 0.7),
    summarizer=RoleConfig("s/model", 0.0),
    grader=RoleConfig("grader/model", 0.0),
)
USAGE = Usage(prompt_tokens=100, completion_tokens=20, cost=0.5)


def graded(*kinds: str, target: str = "reached") -> dict[str, Any]:
    """A Grader answer with one verdict per kind, numbered from 1."""
    return {
        "ambiguities": [
            {"number": n, "verdict": k, "evidence": f"quote {n}", "reason": "r"}
            for n, k in enumerate(kinds, start=1)
        ],
        "target_question": {"verdict": target, "evidence": "a quote", "reason": "r"},
    }


class Recorder:
    """Gives each run an ID and a sink that keeps its events, as the run
    folder would."""

    def __init__(self) -> None:
        self.sinks: dict[str, RecordingSink] = {}

    def __call__(self, expectation: Expectation) -> tuple[str, Sequence[EventSink]]:
        run_id = f"20261202-120000-{expectation.name}"
        self.sinks[run_id] = RecordingSink()
        return run_id, [self.sinks[run_id]]


def evaluate(
    llm: Any, *expectations: Expectation, jobs: int = 1
) -> tuple[list[RequestResult], list[str], Recorder]:
    recorder = Recorder()
    progress: list[str] = []
    service = EvalService(llm, StaticPrompts(), CONFIG, render_decision_markdown)
    results = service.run_and_grade(
        list(expectations),
        SYSTEM_CONTEXT,
        record=recorder,
        jobs=jobs,
        progress=lambda result: progress.append(result.name),
    )
    return results, progress, recorder


def test_a_completed_run_is_deliberated_then_graded():
    llm = ScriptedLlm([*SATISFIED_IN_ROUND_2, graded("surfaced", "partly")], USAGE)

    (result,), progress, recorder = evaluate(llm, RIGHT_CONTACT)

    assert result.status == "graded"
    assert result.run_id == "20261202-120000-right-contact"
    assert (result.termination_reason, result.rounds) == ("satisfied", 2)
    assert result.models == {"proposer": "p/model", "critic": "c/model", "summarizer": "s/model"}
    assert result.run_stats.cost == pytest.approx(2.5)  # five debate calls
    assert result.grading_usage.cost == pytest.approx(0.5)  # one grading call
    assert [a.verdict for a in result.ambiguities] == ["surfaced", "partly"]
    assert [c.model for c in llm.calls] == [
        "p/model",
        "c/model",
        "p/model",
        "c/model",
        "s/model",
        "grader/model",
    ]
    # The run wrote its normal events, ending on its Decision Document.
    assert recorder.sinks[result.run_id].types[-1] == "decision_ready"
    assert progress == ["right-contact"]


SECOND = RIGHT_CONTACT.model_copy(update={"name": "second", "title": "Second request"})


def test_an_aborted_deliberation_is_reported_failed_and_left_out_of_the_totals():
    refused = LlmError("OpenRouter refused the call: 402 Insufficient credits")
    llm = ScriptedLlm([refused, *SATISFIED_IN_ROUND_2, graded("missed", "surfaced")], USAGE)

    (failed, done), progress, recorder = evaluate(llm, RIGHT_CONTACT, SECOND)

    assert failed.status == "run_failed"
    assert failed.error == "proposer: OpenRouter refused the call: 402 Insufficient credits"
    assert failed.run_id == "20261202-120000-right-contact"
    assert failed.ambiguities == []
    assert failed.target_verdict is None
    assert recorder.sinks[failed.run_id].types[-1] == "run_failed"
    # The failure costs the next request nothing: it is still run and graded.
    assert done.status == "graded"
    assert progress == ["right-contact", "second"]
    assert headline_text(headline([failed, done])) == (
        "1/2 runs completed · 1/2 Hidden Ambiguities surfaced (0 partly, 1 missed) · "
        "1/1 Target Questions reached"
    )


class ConcurrentLlm:
    """Plays one whole run (debate, then grading) per call sequence on each
    worker thread, and records how many runs are in flight at once. The first
    two runs wait for each other, so they must overlap."""

    def __init__(self, run: list[dict[str, Any]]) -> None:
        self._run = run
        self._local = threading.local()
        self._lock = threading.Lock()
        self._started = 0
        self._meet = threading.Barrier(2, timeout=5)
        self.in_flight = 0
        self.most_in_flight = 0

    def complete(self, **_: Any) -> LlmResponse:
        position = getattr(self._local, "position", 0)
        self._local.position = (position + 1) % len(self._run)
        if position == 0:
            with self._lock:
                self._started += 1
                first_two = self._started <= 2
                self.in_flight += 1
                self.most_in_flight = max(self.most_in_flight, self.in_flight)
            if first_two:
                self._meet.wait()
        if position == len(self._run) - 1:
            with self._lock:
                self.in_flight -= 1
        return LlmResponse(arguments=self._run[position], usage=USAGE)


def test_up_to_jobs_runs_happen_at_once_and_results_keep_the_requests_order():
    llm = ConcurrentLlm([*SATISFIED_IN_ROUND_2, graded("surfaced", "surfaced")])
    third = RIGHT_CONTACT.model_copy(update={"name": "third"})

    results, progress, _ = evaluate(llm, RIGHT_CONTACT, SECOND, third, jobs=2)

    assert llm.most_in_flight == 2
    assert [r.name for r in results] == ["right-contact", "second", "third"]
    assert [r.status for r in results] == ["graded"] * 3
    assert sorted(progress) == ["right-contact", "second", "third"]


def test_an_unexpected_error_in_one_deliberation_fails_that_request_only():
    llm = ScriptedLlm(
        [RuntimeError("socket closed"), *SATISFIED_IN_ROUND_2, graded("surfaced", "surfaced")],
        USAGE,
    )

    (failed, done), _, _ = evaluate(llm, RIGHT_CONTACT, SECOND)

    assert failed.status == "run_failed"
    assert failed.error == "unexpected RuntimeError: socket closed"
    assert done.status == "graded"
