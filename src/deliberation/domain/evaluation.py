"""The Eval: what a good Deliberation of each example Feature Request should
bring out, the Grader's turn schema, the verdicts, and the totals. The Grader
grades a finished Decision Document; it takes no part in the debate and has
no say in how it ends.
"""

from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, Field

from deliberation.domain.decision import RunStats
from deliberation.domain.events import Usage
from deliberation.domain.termination import TerminationReason

AmbiguityVerdictKind = Literal["surfaced", "partly", "missed"]
TargetVerdictKind = Literal["reached", "not_reached"]


class Expectation(BaseModel):
    """One example Feature Request and the yardstick it is graded against.
    ``name`` is its request file's stem, e.g. ``goes-cold``."""

    name: str
    title: str
    request: str
    hidden_ambiguities: list[str]
    target_question: str


def find_expectation(request: str, expectations: Sequence[Expectation]) -> Expectation | None:
    """The expectation whose Feature Request a run deliberated, if any."""
    wanted = request.strip()
    return next((e for e in expectations if e.request.strip() == wanted), None)


# The Grader's turn.


class AmbiguityVerdict(BaseModel):
    number: int = Field(description="The Hidden Ambiguity's number, as listed in the briefing.")
    verdict: AmbiguityVerdictKind
    evidence: str = Field(
        description="A quote from the Decision Document, or an empty string when missed."
    )
    reason: str = Field(description="One line: why this verdict; for missed, what was lacking.")


class TargetQuestionVerdict(BaseModel):
    verdict: TargetVerdictKind
    evidence: str = Field(
        description="A quote from the Decision Document, or an empty string when not reached."
    )
    reason: str = Field(description="One line: why this verdict.")


class GraderTurn(BaseModel):
    ambiguities: list[AmbiguityVerdict]
    target_question: TargetQuestionVerdict


def verdict_problem(turn: GraderTurn, ambiguity_count: int) -> str | None:
    """What makes a valid Grader turn unusable: anything but exactly one
    verdict per Hidden Ambiguity, by number."""
    numbers = [v.number for v in turn.ambiguities]
    expected = list(range(1, ambiguity_count + 1))
    if sorted(numbers) == expected:
        return None
    missing = [n for n in expected if n not in numbers]
    repeated = sorted({n for n in numbers if numbers.count(n) > 1})
    unknown = sorted({n for n in numbers if n not in expected})
    problems = []
    if missing:
        problems.append(f"no verdict for Hidden Ambiguities {missing}")
    if repeated:
        problems.append(f"more than one verdict for {repeated}")
    if unknown:
        problems.append(f"verdicts for numbers that do not exist: {unknown}")
    return (
        f"Give exactly one verdict for each Hidden Ambiguity 1 to {ambiguity_count}: "
        + "; ".join(problems)
        + "."
    )


# The results.


class GradedAmbiguity(BaseModel):
    ambiguity: str
    verdict: AmbiguityVerdictKind
    evidence: str
    reason: str


class RequestResult(BaseModel):
    """One request of an Eval. Only a ``graded`` result counts in the totals:
    a run that failed, or whose grading failed, is reported apart and never as
    missed."""

    name: str
    title: str
    run_id: str
    status: Literal["graded", "run_failed", "grading_failed"]
    error: str | None = None
    termination_reason: TerminationReason | None = None
    rounds: int = 0
    models: dict[str, str] = Field(default_factory=dict)
    run_stats: RunStats = Field(default_factory=RunStats)
    grading_usage: Usage = Field(default_factory=Usage)
    ambiguities: list[GradedAmbiguity] = Field(default_factory=list)
    target_question: str
    target_verdict: TargetQuestionVerdict | None = None


class Headline(BaseModel):
    runs: int
    completed: int
    grading_failures: int
    ambiguities: int
    surfaced: int
    partly: int
    missed: int
    target_questions: int
    reached: int

    def text(self) -> str:
        line = (
            f"{self.completed}/{self.runs} runs completed · "
            f"{self.surfaced}/{self.ambiguities} Hidden Ambiguities surfaced "
            f"({self.partly} partly, {self.missed} missed) · "
            f"{self.reached}/{self.target_questions} Target Questions reached"
        )
        if self.grading_failures:
            line += f" · {self.grading_failures} grading failed"
        return line


def headline(results: Sequence[RequestResult]) -> Headline:
    """The totals of an Eval. A run that failed is not completed; one whose
    grading failed is completed but left out of the verdict totals."""
    graded = [r for r in results if r.status == "graded"]
    verdicts = [a.verdict for r in graded for a in r.ambiguities]
    return Headline(
        runs=len(results),
        completed=sum(r.status != "run_failed" for r in results),
        grading_failures=sum(r.status == "grading_failed" for r in results),
        ambiguities=len(verdicts),
        surfaced=verdicts.count("surfaced"),
        partly=verdicts.count("partly"),
        missed=verdicts.count("missed"),
        target_questions=len(graded),
        reached=sum(
            r.target_verdict is not None and r.target_verdict.verdict == "reached" for r in graded
        ),
    )


class EvalReport(BaseModel):
    created: str
    grader_model: str
    headline: Headline
    results: list[RequestResult]
