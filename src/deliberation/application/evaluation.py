"""The Eval service: grades finished Decision Documents against the Hidden
Ambiguities and Target Question of their Feature Requests, one forced Grader
call each through the LLM port. The Grader runs only after a Deliberation has
ended and has no say in how it ends.

Like the agents, the Grader is re-asked once with the error when its answer
fails validation; a second failure, or a failed call, is a grading failure,
never a "missed".
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from pydantic import ValidationError

from deliberation.application.briefings import grader_briefing
from deliberation.application.config import EngineConfig
from deliberation.application.ports import (
    InvalidOutputError,
    LlmClient,
    LlmError,
    PromptRepository,
)
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.evaluation import (
    GRADER,
    Expectation,
    GradedAmbiguity,
    GraderTurn,
    RequestResult,
    TargetQuestionVerdict,
    verdict_problem,
)
from deliberation.domain.events import Usage


@dataclass(frozen=True)
class FinishedRun:
    """A Deliberation that reached its Decision Document, and the models that
    debated it."""

    run_id: str
    document: DecisionDocument
    models: Mapping[str, str]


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

    def _grade_one(self, expectation: Expectation, run: FinishedRun) -> RequestResult:
        document = run.document
        usages: list[Usage] = []
        error: str | None = None
        ambiguities: list[GradedAmbiguity] = []
        target_verdict: TargetQuestionVerdict | None = None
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
        )

    def _ask(
        self, expectation: Expectation, document: DecisionDocument, usages: list[Usage]
    ) -> GraderTurn:
        briefing = grader_briefing(
            expectation.request,
            self._render(document),
            expectation.hidden_ambiguities,
            expectation.target_question,
        )
        count = len(expectation.hidden_ambiguities)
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
            problem = verdict_problem(turn, count)
            if problem is None:
                return turn
        raise GradingError(f"grader produced invalid output twice: {problem}")
