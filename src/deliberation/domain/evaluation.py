"""The Eval: what a good Deliberation of each example Feature Request should
bring out, the Grader's turn schema, the verdicts, the debate-quality counts
read from a run's events, and the totals. The Grader grades a finished
Decision Document; it takes no part in the debate and has no say in how it
ends.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Literal

from pydantic import BaseModel, Field

from deliberation.domain.decision import RunStats
from deliberation.domain.events import (
    Event,
    RuleViolationEvent,
    SignalRejected,
    Terminated,
    TurnCompleted,
    Usage,
)
from deliberation.domain.termination import TerminationReason

# The Eval's role, beside the Deliberation's three (turns.Role).
GRADER = "grader"

AmbiguityVerdictKind = Literal["surfaced", "partly", "missed"]
TargetVerdictKind = Literal["reached", "not_reached"]
PitfallVerdictKind = Literal["avoided", "fell_in"]
OwnerVerdictKind = Literal["owned", "wrong_owner", "unowned"]


class Expectation(BaseModel):
    """One example Feature Request and the yardstick it is graded against.
    ``name`` is its request file's stem, e.g. ``goes-cold``."""

    name: str
    title: str
    request: str
    hidden_ambiguities: list[str]
    target_question: str
    # The kind of role that should own the Target Question's decision, and
    # the outcomes a good Decision Document avoids. Both optional: a request
    # without them is graded on coverage alone.
    owner: str | None = None
    pitfalls: list[str] = Field(default_factory=list)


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


class PitfallVerdict(BaseModel):
    number: int = Field(description="The Pitfall's number, as listed in the briefing.")
    verdict: PitfallVerdictKind
    evidence: str = Field(
        description="For fell_in, a quote from the Decision Document that commits the Pitfall; "
        "for avoided, a quote that guards against it, or an empty string."
    )
    reason: str = Field(description="One line: why this verdict.")


class OwnerVerdict(BaseModel):
    verdict: OwnerVerdictKind
    evidence: str = Field(
        description="A quote naming who decides, or an empty string when nobody is named."
    )
    reason: str = Field(description="One line: who the document gives the decision to, and why.")


class GraderTurn(BaseModel):
    ambiguities: list[AmbiguityVerdict]
    target_question: TargetQuestionVerdict
    pitfalls: list[PitfallVerdict] = Field(
        default_factory=list, description="One verdict per listed Pitfall; empty if none."
    )
    owner: OwnerVerdict | None = Field(
        default=None, description="Required when the briefing names an Expected Owner."
    )


def _numbering_problem(numbers: list[int], count: int, what: str, plural: str) -> str | None:
    expected = list(range(1, count + 1))
    if sorted(numbers) == expected:
        return None
    missing = [n for n in expected if n not in numbers]
    repeated = sorted({n for n in numbers if numbers.count(n) > 1})
    unknown = sorted({n for n in numbers if n not in expected})
    problems = []
    if missing:
        problems.append(f"no verdict for {plural} {missing}")
    if repeated:
        problems.append(f"more than one verdict for {repeated}")
    if unknown:
        problems.append(f"verdicts for numbers that do not exist: {unknown}")
    if count == 0:
        return f"Give no {what} verdicts: no {plural} are listed."
    return f"Give exactly one verdict for each {what} 1 to {count}: " + "; ".join(problems) + "."


def verdict_problem(turn: GraderTurn, expectation: Expectation) -> str | None:
    """What makes a valid Grader turn unusable: anything but exactly one
    verdict per Hidden Ambiguity and per Pitfall, by number, and an owner
    verdict exactly when the expectation names an owner."""
    problems = [
        _numbering_problem(
            [v.number for v in turn.ambiguities],
            len(expectation.hidden_ambiguities),
            "Hidden Ambiguity",
            "Hidden Ambiguities",
        ),
        _numbering_problem(
            [v.number for v in turn.pitfalls], len(expectation.pitfalls), "Pitfall", "Pitfalls"
        ),
    ]
    if expectation.owner is not None and turn.owner is None:
        problems.append("Give an owner verdict: the briefing names an Expected Owner.")
    if expectation.owner is None and turn.owner is not None:
        problems.append("Give no owner verdict: the briefing names no Expected Owner.")
    found = [p for p in problems if p is not None]
    return " ".join(found) if found else None


# Debate quality, counted from a run's events: no model call, no judgement.


class DebateStats(BaseModel):
    """How the debate went, counted from its events. Challenges are counted
    in the final Ledger; responses are the actions the agents recorded."""

    challenges: int = 0
    blocking: int = 0
    resolved: int = 0
    escalated: int = 0
    contested: int = 0
    open: int = 0
    revised: int = 0
    defended: int = 0
    conceded: int = 0
    maintained: int = 0
    rule_violations: int = 0
    violation_kinds: dict[str, int] = Field(default_factory=dict)
    signals_rejected: int = 0

    def __add__(self, other: "DebateStats") -> "DebateStats":
        kinds = Counter(self.violation_kinds) + Counter(other.violation_kinds)
        counts = {
            name: getattr(self, name) + getattr(other, name)
            for name in type(self).model_fields
            if name != "violation_kinds"
        }
        return DebateStats(**counts, violation_kinds=dict(sorted(kinds.items())))


# The action words (turns.py) that count as responses, per role.
_RESPONSES = {
    ("proposer", "revise"): "revised",
    ("proposer", "defend"): "defended",
    ("proposer", "concede"): "conceded",
    ("critic", "maintain"): "maintained",
}


def debate_stats(events: Iterable[Event]) -> DebateStats:
    """Count a finished run's debate: its final Challenges by severity and
    status, the Proposer's revisions, defences and concessions, the Critic's
    maintained Challenges, rule violations and rejected Satisfaction Signals."""
    counts: Counter[str] = Counter()
    kinds: Counter[str] = Counter()
    challenges: dict[str, object] = {}
    for event in events:
        if isinstance(event, TurnCompleted):
            for action in event.actions:
                field = _RESPONSES.get((event.role, action.split(" ", 1)[0]))
                if field is not None:
                    counts[field] += 1
        elif isinstance(event, RuleViolationEvent):
            kinds[event.kind] += 1
        elif isinstance(event, SignalRejected):
            counts["signals_rejected"] += 1
        elif isinstance(event, Terminated):
            challenges = event.ledger.get("challenges") or {}
    for challenge in challenges.values():
        if not isinstance(challenge, dict):
            continue
        counts["challenges"] += 1
        counts["blocking"] += challenge.get("severity") == "blocking"
        status = challenge.get("status")
        if status in ("resolved", "escalated", "contested", "open"):
            counts[status] += 1
    return DebateStats(
        **counts,
        rule_violations=sum(kinds.values()),
        violation_kinds=dict(sorted(kinds.items())),
    )


# The results.


class GradedAmbiguity(BaseModel):
    ambiguity: str
    verdict: AmbiguityVerdictKind
    evidence: str
    reason: str


class GradedPitfall(BaseModel):
    pitfall: str
    verdict: PitfallVerdictKind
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
    pitfalls: list[GradedPitfall] = Field(default_factory=list)
    owner: str | None = None
    owner_verdict: OwnerVerdict | None = None
    # Counted from the run's events; None when they were not available.
    debate: DebateStats | None = None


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
    # Reports written before Pitfalls, owners and debate counts load as zero.
    pitfalls: int = 0
    fell_in: int = 0
    owners: int = 0
    owned: int = 0
    debate: DebateStats = Field(default_factory=DebateStats)


def headline(results: Sequence[RequestResult]) -> Headline:
    """The totals of an Eval. A run that failed is not completed; one whose
    grading failed is completed but left out of the verdict totals."""
    graded = [r for r in results if r.status == "graded"]
    verdicts = [a.verdict for r in graded for a in r.ambiguities]
    pitfalls = [p.verdict for r in graded for p in r.pitfalls]
    owners = [r.owner_verdict.verdict for r in graded if r.owner_verdict is not None]
    debate = sum((r.debate for r in results if r.debate is not None), DebateStats())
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
        pitfalls=len(pitfalls),
        fell_in=pitfalls.count("fell_in"),
        owners=len(owners),
        owned=owners.count("owned"),
        debate=debate,
    )


class RunGrade(BaseModel):
    """One run graded on its own, from the viewer, and the model that graded it."""

    grader_model: str
    result: RequestResult


class EvalReport(BaseModel):
    created: str
    grader_model: str
    headline: Headline
    results: list[RequestResult]
