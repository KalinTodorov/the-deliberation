"""The Eval service: grades finished Decision Documents against the Hidden
Ambiguities and Target Question of their Feature Requests, one forced Grader
call each through the LLM port. The Grader runs only after a Deliberation has
ended and has no say in how it ends.

A fresh Eval first deliberates each request through the deliberation service,
several at once. A Deliberation that aborts is reported as a failed run, with
its error, and is never graded.

Like the agents, the Grader is re-asked once with the error when its answer
fails validation; a second failure, or a failed call, is a grading failure,
never a "missed".
"""

from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from pydantic import ValidationError

from deliberation.application.briefings import grader_briefing
from deliberation.application.config import EngineConfig
from deliberation.application.ports import (
    EventSink,
    InvalidOutputError,
    LlmClient,
    LlmError,
    PromptRepository,
)
from deliberation.application.service import DeliberationError, DeliberationService
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.evaluation import (
    GRADER,
    DebateStats,
    Expectation,
    GradedAmbiguity,
    GradedPitfall,
    GraderTurn,
    OwnerVerdict,
    RequestResult,
    TargetQuestionVerdict,
    debate_stats,
    verdict_problem,
)
from deliberation.domain.events import Event, Usage


@dataclass(frozen=True)
class FinishedRun:
    """A Deliberation that reached its Decision Document, the models that
    debated it, and its events, from which the debate is counted (none when
    they are not available)."""

    run_id: str
    document: DecisionDocument
    models: Mapping[str, str]
    events: Sequence[Event] = ()


class _Collect:
    """An event sink that keeps a run's events for its debate counts."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    def emit(self, event: Event) -> None:
        self.events.append(event)


# Opens the record of a fresh run of an expectation's Feature Request: its run
# ID and the sinks that keep its events (in the CLI, its normal run folder).
RecordRun = Callable[[Expectation], tuple[str, Sequence[EventSink]]]


class GradingError(Exception):
    """The Grader gave no usable answer: invalid twice, or a failed call."""


class EvalService:
    def __init__(
        self,
        llm: LlmClient,
        prompts: PromptRepository,
        config: EngineConfig,
        render: Callable[[DecisionDocument], str],
    ) -> None:
        self._llm = llm
        self._prompts = prompts
        self._config = config
        self._render = render

    def grade(self, runs: Sequence[tuple[Expectation, FinishedRun]]) -> list[RequestResult]:
        """Grade each finished run against its expectation, in order."""
        return [self._grade_one(expectation, run) for expectation, run in runs]

    def run_and_grade(
        self,
        expectations: Sequence[Expectation],
        system_context: str,
        *,
        record: RecordRun,
        jobs: int,
        progress: Callable[[RequestResult], None],
    ) -> list[RequestResult]:
        """Deliberate each expectation's Feature Request anew, then grade it,
        up to ``jobs`` at once. ``progress`` hears of each result as it is
        ready, on the caller's thread; the results keep the expectations'
        order."""
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {
                pool.submit(self._run_and_grade_one, expectation, system_context, record): n
                for n, expectation in enumerate(expectations)
            }
            results: dict[int, RequestResult] = {}
            for future in as_completed(futures):
                result = future.result()
                progress(result)
                results[futures[future]] = result
        return [results[n] for n in range(len(expectations))]

    def _run_and_grade_one(
        self, expectation: Expectation, system_context: str, record: RecordRun
    ) -> RequestResult:
        """One request, deliberated then graded. Whatever stops its
        Deliberation, even an unexpected error, fails this request only: the
        others still run, and the Eval still writes its report."""
        run_id = ""
        collected = _Collect()
        try:
            run_id, sinks = record(expectation)
            service = DeliberationService(
                self._llm, self._prompts, [*sinks, collected], self._config
            )
            document = service.run(expectation.request, system_context)
        except Exception as error:
            message = (
                str(error)
                if isinstance(error, DeliberationError)
                else f"unexpected {type(error).__name__}: {error}"
            )
            return RequestResult(
                name=expectation.name,
                title=expectation.title,
                run_id=run_id,
                status="run_failed",
                error=message,
                models=self._config.models(),
                target_question=expectation.target_question,
            )
        run = FinishedRun(run_id, document, self._config.models(), collected.events)
        return self._grade_one(expectation, run)

    def _grade_one(self, expectation: Expectation, run: FinishedRun) -> RequestResult:
        document = run.document
        usages: list[Usage] = []
        error: str | None = None
        ambiguities: list[GradedAmbiguity] = []
        target_verdict: TargetQuestionVerdict | None = None
        pitfalls: list[GradedPitfall] = []
        owner_verdict: OwnerVerdict | None = None
        try:
            turn = self._ask(expectation, document, usages)
        except GradingError as failure:
            error = str(failure)
        else:
            by_number = {v.number: v for v in turn.ambiguities}
            ambiguities = [
                GradedAmbiguity(ambiguity=text, **by_number[n].model_dump(exclude={"number"}))
                for n, text in enumerate(expectation.hidden_ambiguities, start=1)
            ]
            target_verdict = turn.target_question
            by_pitfall = {v.number: v for v in turn.pitfalls}
            pitfalls = [
                GradedPitfall(pitfall=text, **by_pitfall[n].model_dump(exclude={"number"}))
                for n, text in enumerate(expectation.pitfalls, start=1)
            ]
            owner_verdict = turn.owner
        debate: DebateStats | None = debate_stats(run.events) if run.events else None
        return RequestResult(
            name=expectation.name,
            title=expectation.title,
            run_id=run.run_id,
            termination_reason=document.termination_reason,
            rounds=document.rounds,
            models=dict(run.models),
            run_stats=document.run_stats,
            grading_usage=Usage(
                prompt_tokens=sum(u.prompt_tokens for u in usages),
                completion_tokens=sum(u.completion_tokens for u in usages),
                cost=sum(u.cost for u in usages),
                latency_ms=sum(u.latency_ms for u in usages),
            ),
            status="graded" if error is None else "grading_failed",
            error=error,
            ambiguities=ambiguities,
            target_question=expectation.target_question,
            target_verdict=target_verdict,
            pitfalls=pitfalls,
            owner=expectation.owner,
            owner_verdict=owner_verdict,
            debate=debate,
        )

    def _ask(
        self, expectation: Expectation, document: DecisionDocument, usages: list[Usage]
    ) -> GraderTurn:
        briefing = grader_briefing(
            expectation.request,
            self._render(document),
            expectation.hidden_ambiguities,
            expectation.target_question,
            expectation.owner,
            expectation.pitfalls,
        )
        problem: str | None = None
        for _ in range(2):
            prompt = briefing
            if problem is not None:
                prompt = (
                    f"{briefing}\n\nYour previous output was invalid.\n{problem}\n"
                    "Return corrected tool arguments."
                )
            try:
                response = self._llm.complete(
                    model=self._config.grader.model,
                    temperature=self._config.grader.temperature,
                    system_prompt=self._prompts.get(GRADER),
                    briefing=prompt,
                    tool_schema=GraderTurn.model_json_schema(),
                )
            except InvalidOutputError as error:
                usages.append(error.usage)
                problem = str(error)
                continue
            except LlmError as error:
                raise GradingError(f"grader: {error}") from error
            usages.append(response.usage)
            try:
                turn = GraderTurn.model_validate(response.arguments)
            except ValidationError as error:
                problem = f"Arguments: {response.arguments}\nErrors:\n{error}"
                continue
            problem = verdict_problem(turn, expectation)
            if problem is None:
                return turn
        raise GradingError(f"grader produced invalid output twice: {problem}")
