"""Schema-validated agent turns (ADR 0002).

These are the payloads an agent produces. They carry no Ledger IDs for new
items or Challenges: the orchestrator assigns those. Existing items are
referenced by the IDs the agent was shown in its briefing.
"""

from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["proposer", "critic", "summarizer"]
Severity = Literal["blocking", "minor"]
ItemKind = Literal["scope_in", "scope_out", "assumption", "success_criterion"]
ProposerAction = Literal["defend", "revise", "concede"]
CriticAction = Literal["resolve", "maintain", "escalate"]


class Confidence(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    reason: str


class NewChallenge(BaseModel):
    """A Challenge the Critic wants to raise: a target or a named gap."""

    target: str | None = None
    gap: str | None = None
    severity: Severity
    challenge: str
    scenario: str
    resolution_hint: str


class ChallengeVerdict(BaseModel):
    challenge_id: str
    action: CriticAction
    note: str
    deciding_role: str | None = None


class CriticTurn(BaseModel):
    verdicts: list[ChallengeVerdict] = Field(default_factory=list)
    new_challenges: list[NewChallenge] = Field(default_factory=list)
    message: str
    satisfied: bool = False
    confidence: Confidence


class ChallengeResponse(BaseModel):
    challenge_id: str
    action: ProposerAction
    argument: str
    replacement: str | None = None


class NewItem(BaseModel):
    kind: ItemKind
    text: str
    answers_challenge: str | None = None


class ProposerTurn(BaseModel):
    responses: list[ChallengeResponse] = Field(default_factory=list)
    new_items: list[NewItem] = Field(default_factory=list)
    message: str
    confidence: Confidence


class DraftOpenQuestion(BaseModel):
    challenge_id: str
    question: str


class DraftTension(BaseModel):
    challenge_id: str
    critic: str
    proposer: str


class SummarizerOutput(BaseModel):
    title: str
    summary: str
    key_decisions: list[str] = Field(default_factory=list, max_length=5)
    key_tensions: list[DraftTension] = Field(default_factory=list, max_length=3)
    delivery_notes: list[str] = Field(default_factory=list, max_length=5)
    open_questions: list[DraftOpenQuestion] = Field(default_factory=list)
