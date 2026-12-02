"""The event stream. The deliberation service only emits these; sinks consume
them (console, JSON-lines trace, live log). A replay is a reader of the trace.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from deliberation.domain.turns import Role


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost: float = 0.0
    latency_ms: int = 0


class DeliberationStarted(BaseModel):
    type: Literal["deliberation_started"] = "deliberation_started"
    request: str
    models: dict[str, str]
    round_ceiling: int


class TurnCompleted(BaseModel):
    type: Literal["turn_completed"] = "turn_completed"
    round: int
    role: Role
    message: str
    confidence: float
    confidence_reason: str
    actions: list[str] = Field(default_factory=list)
    ledger: dict[str, Any] = Field(default_factory=dict)
    usage: Usage = Field(default_factory=Usage)


class RuleViolationEvent(BaseModel):
    type: Literal["rule_violation"] = "rule_violation"
    round: int
    kind: str
    detail: str
    item_id: str | None = None


class RoundScored(BaseModel):
    type: Literal["round_scored"] = "round_scored"
    round: int
    score: int
    delta: int | None
    proposer_confidence: float
    critic_confidence: float
    confidence_gaps: list[str] = Field(default_factory=list)


class SignalRejected(BaseModel):
    type: Literal["signal_rejected"] = "signal_rejected"
    round: int
    reasons: list[str]


class Terminated(BaseModel):
    type: Literal["terminated"] = "terminated"
    reason: Literal["satisfied", "stalemate", "ceiling"]
    explanation: str
    round: int
    # The Ledger once open Challenges are closed (escalated or contested).
    ledger: dict[str, Any] = Field(default_factory=dict)


class DecisionReady(BaseModel):
    type: Literal["decision_ready"] = "decision_ready"
    document: dict[str, Any]


class RunFailed(BaseModel):
    type: Literal["run_failed"] = "run_failed"
    error: str


Event = Annotated[
    DeliberationStarted
    | TurnCompleted
    | RuleViolationEvent
    | RoundScored
    | SignalRejected
    | Terminated
    | DecisionReady
    | RunFailed,
    Field(discriminator="type"),
]

# Every Deliberation's event stream ends on exactly one of these.
FINAL_EVENT_TYPES = ("decision_ready", "run_failed")
