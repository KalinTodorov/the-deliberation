"""The Decision Document, assembled deterministically from the Ledger and
scores. The Summarizer contributes only prose (summary, key tensions, draft
Open Questions); every fact and fate comes from the Ledger, so nothing can be
invented or dropped (SPEC, ticket 02).
"""

from pydantic import BaseModel, Field

from deliberation.domain.events import Usage
from deliberation.domain.ledger import Challenge, Fate, Ledger, ProposalItem
from deliberation.domain.scoring import RoundScore
from deliberation.domain.termination import Termination, TerminationReason
from deliberation.domain.turns import Severity, SummarizerOutput


class RevisionEntry(BaseModel):
    round: int
    text: str


class ChallengeMention(BaseModel):
    id: str
    round: int


class Provenance(BaseModel):
    proposed_round: int
    answers_challenge: str | None = None
    challenged_by: list[ChallengeMention] = Field(default_factory=list)
    revisions: list[RevisionEntry] = Field(default_factory=list)


class ScopeEntry(BaseModel):
    id: str
    text: str
    provenance: Provenance


class AssumptionEntry(BaseModel):
    id: str
    text: str
    fate: Fate


class SuccessCriterionEntry(BaseModel):
    id: str
    text: str


class RejectedEntry(BaseModel):
    id: str
    text: str
    reason: str


class OpenQuestion(BaseModel):
    challenge_id: str
    severity: Severity
    question: str
    why_it_matters: str
    deciding_role: str
    contested: bool
    proposer_position: str | None = None
    critic_position: str | None = None


class TrajectoryPoint(BaseModel):
    round: int
    score: int
    delta: int | None


class RunStats(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost: float = 0.0
    duration_ms: int = 0


class DecisionDocument(BaseModel):
    request: str
    termination_reason: TerminationReason
    termination_explanation: str
    rounds: int
    summary: str
    scope_in: list[ScopeEntry]
    scope_out: list[ScopeEntry]
    assumptions: list[AssumptionEntry]
    success_criteria: list[SuccessCriterionEntry]
    rejected: list[RejectedEntry]
    open_questions: list[OpenQuestion]
    key_tensions: list[str]
    trajectory: list[TrajectoryPoint]
    confidence_gaps: list[str]
    run_stats: RunStats


def _provenance(item: ProposalItem, ledger: Ledger) -> Provenance:
    return Provenance(
        proposed_round=item.proposed_round,
        answers_challenge=item.answers_challenge,
        challenged_by=[
            ChallengeMention(id=c.id, round=c.raised_round)
            for c in ledger.challenges_against(item.id)
        ],
        revisions=[RevisionEntry(round=r.round, text=r.text) for r in item.revisions],
    )


def _rejection_reason(item: ProposalItem, ledger: Ledger) -> str:
    challenge = ledger.withdrawing_challenge(item)
    if challenge is None:
        return "Withdrawn by the Proposer."
    return f"Conceded to {challenge.id}: {challenge.proposer_argument}"


def _open_question(challenge: Challenge, drafts: dict[str, str]) -> OpenQuestion:
    contested = challenge.status == "contested"
    question = drafts.get(challenge.id) or challenge.resolution_hint or challenge.challenge
    return OpenQuestion(
        challenge_id=challenge.id,
        severity=challenge.severity,
        question=question,
        why_it_matters=challenge.scenario,
        deciding_role=challenge.deciding_role or "the product owner",
        contested=contested,
        proposer_position=challenge.proposer_argument if contested else None,
        critic_position=challenge.challenge if contested else None,
    )


def assemble(
    *,
    request: str,
    ledger: Ledger,
    scores: list[RoundScore],
    summarizer: SummarizerOutput,
    termination: Termination,
    usages: list[Usage],
    duration_ms: int,
) -> DecisionDocument:
    items = list(ledger.items.values())
    scope_in = [
        ScopeEntry(id=i.id, text=i.text, provenance=_provenance(i, ledger))
        for i in items
        if i.kind == "scope_in" and i.status != "withdrawn"
    ]
    scope_out = [
        ScopeEntry(id=i.id, text=i.text, provenance=_provenance(i, ledger))
        for i in items
        if i.kind == "scope_out" and i.status != "withdrawn"
    ]
    assumptions = [
        AssumptionEntry(id=i.id, text=i.text, fate=ledger.fate(i))
        for i in items
        if i.kind == "assumption"
    ]
    criteria = [
        SuccessCriterionEntry(id=i.id, text=i.text)
        for i in items
        if i.kind == "success_criterion" and i.status != "withdrawn"
    ]
    rejected = [
        RejectedEntry(id=i.id, text=i.text, reason=_rejection_reason(i, ledger))
        for i in items
        if i.status == "withdrawn"
    ]
    drafts = {d.challenge_id: d.question for d in summarizer.open_questions}
    questions = [
        _open_question(c, drafts)
        for c in ledger.challenges.values()
        if c.status in ("escalated", "contested")
    ]
    questions.sort(key=lambda q: (q.severity != "blocking", q.challenge_id))
    gaps = [g for s in scores for g in s.confidence_gaps]
    stats = RunStats(
        prompt_tokens=sum(u.prompt_tokens for u in usages),
        completion_tokens=sum(u.completion_tokens for u in usages),
        cost=sum(u.cost for u in usages),
        duration_ms=duration_ms,
    )
    return DecisionDocument(
        request=request,
        termination_reason=termination.reason,
        termination_explanation=termination.explanation,
        rounds=ledger.round,
        summary=summarizer.summary,
        scope_in=scope_in,
        scope_out=scope_out,
        assumptions=assumptions,
        success_criteria=criteria,
        rejected=rejected,
        open_questions=questions,
        key_tensions=summarizer.key_tensions,
        trajectory=[TrajectoryPoint(round=s.round, score=s.score, delta=s.delta) for s in scores],
        confidence_gaps=gaps,
        run_stats=stats,
    )
