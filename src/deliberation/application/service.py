"""The deliberation service: a short, explicit loop over the LLM port
(ADR 0001). It only emits events; sinks consume them. Invalid output is
re-asked once with the validation error, then the run aborts cleanly.
"""

import time
from collections.abc import Sequence
from typing import Literal, TypeVar

from pydantic import BaseModel, ValidationError

from deliberation.application.briefings import (
    critic_briefing,
    proposer_briefing,
    render_critic_turn,
    render_proposer_turn,
    summarizer_briefing,
)
from deliberation.application.config import EngineConfig
from deliberation.application.ports import EventSink, LlmClient, PromptRepository
from deliberation.domain.decision import DecisionDocument, assemble
from deliberation.domain.events import (
    DecisionReady,
    DeliberationStarted,
    Event,
    RoundScored,
    RuleViolationEvent,
    RunFailed,
    SignalRejected,
    Terminated,
    TurnCompleted,
    Usage,
)
from deliberation.domain.ledger import Ledger, RuleViolation
from deliberation.domain.scoring import RoundScore, confidence_gaps, disagreement_score
from deliberation.domain.termination import Termination, decide_termination, validate_signal
from deliberation.domain.turns import Confidence, CriticTurn, ProposerTurn, SummarizerOutput

T = TypeVar("T", bound=BaseModel)
Role = Literal["proposer", "critic", "summarizer"]


class DeliberationError(Exception):
    """A run aborted cleanly after invalid output twice."""


class DeliberationService:
    def __init__(
        self,
        llm: LlmClient,
        prompts: PromptRepository,
        sinks: Sequence[EventSink],
        config: EngineConfig,
    ) -> None:
        self._llm = llm
        self._prompts = prompts
        self._sinks = sinks
        self._config = config

    def _emit(self, event: Event) -> None:
        for sink in self._sinks:
            sink.emit(event)

    def _emit_violations(self, round_number: int, violations: Sequence[RuleViolation]) -> None:
        for v in violations:
            self._emit(
                RuleViolationEvent(
                    round=round_number, kind=v.kind, detail=v.detail, item_id=v.item_id
                )
            )

    def _emit_turn(
        self,
        round_number: int,
        role: Role,
        message: str,
        confidence: Confidence,
        actions: list[str],
        ledger: Ledger,
        usage: Usage,
    ) -> None:
        self._emit(
            TurnCompleted(
                round=round_number,
                role=role,
                message=message,
                confidence=confidence.score,
                confidence_reason=confidence.reason,
                actions=actions,
                ledger=ledger.snapshot(),
                usage=usage,
            )
        )

    def _ask(self, role: str, schema: type[T], briefing: str, usages: list[Usage]) -> T:
        system_prompt = self._prompts.get(role)
        tool_schema = schema.model_json_schema()
        role_config = {
            "proposer": self._config.proposer,
            "critic": self._config.critic,
            "summarizer": self._config.summarizer,
        }[role]
        response = self._llm.complete(
            model=role_config.model,
            temperature=role_config.temperature,
            system_prompt=system_prompt,
            briefing=briefing,
            tool_schema=tool_schema,
        )
        usages.append(response.usage)
        try:
            return schema.model_validate(response.arguments)
        except ValidationError as first:
            retry = (
                f"{briefing}\n\nYour previous output was invalid.\n"
                f"Arguments: {response.arguments}\nErrors:\n{first}\n"
                "Return corrected tool arguments."
            )
            second_response = self._llm.complete(
                model=role_config.model,
                temperature=role_config.temperature,
                system_prompt=system_prompt,
                briefing=retry,
                tool_schema=tool_schema,
            )
            usages.append(second_response.usage)
            try:
                return schema.model_validate(second_response.arguments)
            except ValidationError as second:
                raise DeliberationError(
                    f"{role} produced invalid output twice: {second}"
                ) from second

    def run(self, request: str, system_context: str) -> DecisionDocument:
        start = time.monotonic()
        usages: list[Usage] = []
        self._emit(
            DeliberationStarted(
                request=request,
                models=self._config.models(),
                round_ceiling=self._config.termination.round_ceiling,
            )
        )
        ledger = Ledger()
        scores: list[RoundScore] = []
        transcript: list[str] = []
        quiet_streak = 0
        last_critic_turn: str | None = None
        termination: Termination | None = None
        try:
            for round_number in range(1, self._config.termination.round_ceiling + 1):
                ledger.start_round(round_number)
                proposer_turn = self._ask(
                    "proposer",
                    ProposerTurn,
                    proposer_briefing(system_context, request, ledger, last_critic_turn),
                    usages,
                )
                self._emit_violations(round_number, ledger.apply_proposer_turn(proposer_turn))
                new_items = ledger.items_proposed_in(round_number)
                self._emit_turn(
                    round_number,
                    "proposer",
                    proposer_turn.message,
                    proposer_turn.confidence,
                    [f"{r.action} {r.challenge_id}" for r in proposer_turn.responses]
                    + [f"new {i.id}" for i in new_items],
                    ledger,
                    usages[-1],
                )
                last_proposer_turn = render_proposer_turn(round_number, proposer_turn, new_items)
                transcript.append(last_proposer_turn)

                critic_turn = self._ask(
                    "critic",
                    CriticTurn,
                    critic_briefing(
                        system_context,
                        request,
                        ledger,
                        last_proposer_turn,
                        self._config.termination,
                        self._config.challenge_rules.per_round_limit,
                    ),
                    usages,
                )
                violations = ledger.apply_verdicts(critic_turn.verdicts)
                admission = ledger.admit_challenges(
                    critic_turn.new_challenges, self._config.challenge_rules
                )
                self._emit_violations(round_number, violations + admission.violations)
                self._emit_turn(
                    round_number,
                    "critic",
                    critic_turn.message,
                    critic_turn.confidence,
                    [f"{v.action} {v.challenge_id}" for v in critic_turn.verdicts]
                    + [f"new {c.id}" for c in admission.admitted]
                    + [f"dropped {d.id}" for d in admission.dropped],
                    ledger,
                    usages[-1],
                )
                last_critic_turn = render_critic_turn(
                    round_number, critic_turn, admission.admitted, admission.dropped
                )
                transcript.append(last_critic_turn)

                signal_valid = False
                if critic_turn.satisfied:
                    rejection = validate_signal(
                        round_number,
                        [c.id for c in ledger.open_blocking()],
                        self._config.termination,
                    )
                    if rejection is not None:
                        self._emit(
                            SignalRejected(round=round_number, reasons=list(rejection.reasons))
                        )
                    else:
                        signal_valid = True

                blocking = len(ledger.open_blocking())
                minor = len(ledger.open_challenges()) - blocking
                score = disagreement_score(blocking, minor)
                delta = None if not scores else score - scores[-1].score
                gaps = confidence_gaps(
                    proposer_turn.confidence.score, critic_turn.confidence.score, blocking
                )
                scores.append(
                    RoundScore(
                        round_number,
                        score,
                        delta,
                        proposer_turn.confidence.score,
                        critic_turn.confidence.score,
                        gaps,
                    )
                )
                self._emit(
                    RoundScored(
                        round=round_number,
                        score=score,
                        delta=delta,
                        proposer_confidence=proposer_turn.confidence.score,
                        critic_confidence=critic_turn.confidence.score,
                        confidence_gaps=list(gaps),
                    )
                )

                quiet_streak = 0 if ledger.changed_this_round else quiet_streak + 1
                termination = decide_termination(
                    round_number=round_number,
                    signal_valid=signal_valid,
                    quiet_streak=quiet_streak,
                    config=self._config.termination,
                )
                if termination is not None:
                    break

        except DeliberationError as error:
            self._emit(RunFailed(error=str(error)))
            raise

        if termination is None:  # pragma: no cover - the ceiling guarantees an ending
            raise DeliberationError("the Deliberation did not terminate")
        if termination.reason == "satisfied":
            ledger.escalate_remaining_minor()
        else:
            ledger.mark_open_contested()
        self._emit(
            Terminated(
                reason=termination.reason, explanation=termination.explanation, round=ledger.round
            )
        )

        try:
            summarizer_output = self._ask(
                "summarizer",
                SummarizerOutput,
                summarizer_briefing(transcript, ledger, termination),
                usages,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
            document = assemble(
                request=request,
                ledger=ledger,
                scores=scores,
                summarizer=summarizer_output,
                termination=termination,
                usages=usages,
                duration_ms=duration_ms,
            )
        except DeliberationError as error:
            self._emit(RunFailed(error=str(error)))
            raise
        self._emit(DecisionReady(document=document.model_dump()))
        return document
