"""The deliberation service: a short, explicit loop over the LLM port
(ADR 0001). It only emits events; sinks consume them. Invalid output is
re-asked once with the validation error, then the Deliberation aborts
cleanly; a failed model call aborts it the same way.
"""

import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from deliberation.application.briefings import (
    critic_briefing,
    proposer_briefing,
    render_critic_turn,
    render_proposer_turn,
    summarizer_briefing,
)
from deliberation.application.config import EngineConfig
from deliberation.application.ports import (
    EventSink,
    InvalidOutputError,
    LlmClient,
    LlmError,
    PromptRepository,
)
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
from deliberation.domain.rules import ProposalRules
from deliberation.domain.scoring import RoundScore, score_round
from deliberation.domain.termination import Termination, decide_termination, validate_signal
from deliberation.domain.turns import (
    Confidence,
    CriticTurn,
    ProposerTurn,
    Role,
    SummarizerOutput,
)

T = TypeVar("T", bound=BaseModel)


class DeliberationError(Exception):
    """A Deliberation aborted cleanly: invalid output twice, or a failed
    model call."""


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

    def _ask(
        self,
        role: Role,
        schema: type[T],
        briefing: str,
        usages: list[Usage],
        missing: Callable[[T], "Shortfall"] | None = None,
    ) -> T:
        """Ask a role for its turn. Invalid output is re-asked once with the
        problem attached; a second failure, or a failed call, aborts.

        A valid turn can still fall short (``missing`` says how). Actions it
        owes but wrote only in its message are a hard shortfall, re-asked up to
        twice; more or longer items than the rules allow are soft, re-asked
        once. The best turn is then accepted: one that records its actions
        always beats one that does not, so a re-ask never replaces a usable
        turn with a worse one, and the Ledger flags whatever is left."""
        role_config = {
            "proposer": self._config.proposer,
            "critic": self._config.critic,
            "summarizer": self._config.summarizer,
        }[role]
        problem: str | None = None
        best: T | None = None
        best_is_hard = True
        invalid = 0
        for attempt in range(3):
            prompt = briefing
            if problem is not None:
                prompt = (
                    f"{briefing}\n\nYour previous output was invalid.\n{problem}\n"
                    "Return corrected tool arguments."
                )
            try:
                response = self._llm.complete(
                    model=role_config.model,
                    temperature=role_config.temperature,
                    system_prompt=self._prompts.get(role),
                    briefing=prompt,
                    tool_schema=schema.model_json_schema(),
                )
            except InvalidOutputError as error:
                usages.append(error.usage)
                problem = str(error)
                invalid += 1
                if invalid == 2 or best is not None:
                    break
                continue
            except LlmError as error:
                raise DeliberationError(f"{role}: {error}") from error
            usages.append(response.usage)
            try:
                turn = schema.model_validate(response.arguments)
            except ValidationError as error:
                problem = f"Arguments: {response.arguments}\nErrors:\n{error}"
                invalid += 1
                if invalid == 2 or best is not None:
                    break
                continue
            shortfall = missing(turn) if missing is not None else Shortfall()
            if not shortfall:
                return turn
            if best is None or best_is_hard or not shortfall.hard:
                best, best_is_hard = turn, bool(shortfall.hard)
            if not best_is_hard and attempt >= 1:
                break  # soft problems get one re-ask; a usable turn is kept
            problem = _repair_note(turn, shortfall)
        if best is not None:
            return best
        raise DeliberationError(f"{role} produced invalid output twice: {problem}")

    def run(self, request: str, system_context: str) -> DecisionDocument:
        """Run one Deliberation. The event stream always ends on decision_ready
        or run_failed, so a live subscriber is never left waiting: an
        unexpected error is reported as run_failed too, then re-raised."""
        try:
            return self._deliberate(request, system_context)
        except DeliberationError as error:
            self._emit(RunFailed(error=str(error)))
            raise
        except Exception as error:
            self._emit(RunFailed(error=f"unexpected {type(error).__name__}: {error}"))
            raise

    def _deliberate(self, request: str, system_context: str) -> DecisionDocument:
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
        for round_number in range(1, self._config.termination.round_ceiling + 1):
            ledger.start_round(round_number)
            proposer_turn = self._ask(
                "proposer",
                ProposerTurn,
                proposer_briefing(system_context, request, ledger, last_critic_turn),
                usages,
                missing=lambda turn: _proposer_shortfall(turn, ledger, self._config.proposal_rules),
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
                missing=lambda turn: _critic_shortfall(turn, ledger),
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
                    [c.id for c in admission.admitted],
                )
                if rejection is not None:
                    self._emit(SignalRejected(round=round_number, reasons=list(rejection.reasons)))
                else:
                    signal_valid = True

            blocking = len(ledger.open_blocking())
            scored = score_round(
                round_number,
                open_blocking=blocking,
                open_minor=len(ledger.open_challenges()) - blocking,
                proposer_confidence=proposer_turn.confidence.score,
                critic_confidence=critic_turn.confidence.score,
                previous=scores[-1] if scores else None,
            )
            scores.append(scored)
            self._emit(RoundScored.model_validate(asdict(scored)))

            quiet_streak = 0 if ledger.changed_this_round else quiet_streak + 1
            termination = decide_termination(
                round_number=round_number,
                signal_valid=signal_valid,
                quiet_streak=quiet_streak,
                open_challenge_ids=[c.id for c in ledger.open_challenges()],
                config=self._config.termination,
            )
            if termination is not None:
                break

        if termination is None:  # pragma: no cover - the ceiling guarantees an ending
            raise DeliberationError("the Deliberation did not terminate")
        if termination.reason == "satisfied":
            ledger.escalate_remaining_minor()
        else:
            ledger.mark_open_contested()
        self._emit(
            Terminated(
                reason=termination.reason,
                explanation=termination.explanation,
                round=ledger.round,
                ledger=ledger.snapshot(),
            )
        )

        summarizer_output = self._ask(
            "summarizer",
            SummarizerOutput,
            summarizer_briefing(transcript, ledger, termination),
            usages,
        )
        document = assemble(
            request=request,
            ledger=ledger,
            scores=scores,
            summarizer=summarizer_output,
            termination=termination,
            usages=usages,
            duration_ms=int((time.monotonic() - start) * 1000),
            models=self._config.models(),
        )
        self._emit(DecisionReady(document=document.model_dump()))
        return document


@dataclass(frozen=True)
class Shortfall:
    """What a valid turn still owes. ``hard``: actions it recorded only in its
    message. ``soft``: more or longer items than the rules allow."""

    hard: tuple[str, ...] = ()
    soft: tuple[str, ...] = ()

    def __bool__(self) -> bool:
        return bool(self.hard or self.soft)


def _repair_note(turn: BaseModel, shortfall: Shortfall) -> str:
    """The re-ask for a usable turn that fell short. It quotes the turn's own
    message, so the model records the decisions it already made instead of
    writing a new turn that can fail the same way."""
    message = getattr(turn, "message", "")
    lines = [*shortfall.hard, *shortfall.soft]
    if message:
        lines.append(f'Your message read:\n"""\n{message}\n"""')
    if shortfall.hard:
        lines.append(
            "The message alone records nothing: only the tool fields reach the Ledger. "
            "Turn every decision the message states into its tool entry, keep the "
            "decisions themselves, and send the complete tool call again with the message."
        )
    return "\n".join(lines)


def _proposer_shortfall(turn: ProposerTurn, ledger: Ledger, rules: ProposalRules) -> Shortfall:
    """What a Proposer turn left out or overdid: actions it owes but recorded
    only in its message (hard), or more or longer items than the rules allow
    (soft)."""
    opening = not ledger.items
    hard: list[str] = []
    if opening and not turn.new_items:
        hard.append(
            "It proposed no Ledger Items: put the opening Proposal's items in "
            "`new_items`, not only in the message."
        )
    owed = [c.id for c in ledger.open_challenges()]
    if owed and not turn.responses:
        hard.append(
            f"It answered none of the open Challenges ({', '.join(owed)}): put one "
            "response per Challenge in `responses`, not only in the message."
        )
    texts: list[tuple[str, str]] = [(item.kind, item.text) for item in turn.new_items]
    texts += [
        (f"revision for {r.challenge_id}", r.replacement)
        for r in turn.responses
        if r.action == "revise" and r.replacement
    ]
    return Shortfall(tuple(hard), tuple(rules.problems(opening, texts)))


def _critic_shortfall(turn: CriticTurn, ledger: Ledger) -> Shortfall:
    """The actions a Critic turn owes but recorded only in its message."""
    if not ledger.challenges and not turn.new_challenges:
        return Shortfall(
            (
                "Its opening review raised no Challenge: put the Challenges in "
                "`new_challenges`, not only in the message.",
            )
        )
    owed = [c.id for c in ledger.open_challenges()]
    if owed and not turn.verdicts:
        return Shortfall(
            (
                f"It gave no verdict on the open Challenges ({', '.join(owed)}): put one "
                "verdict per Challenge in `verdicts`, not only in the message.",
            )
        )
    return Shortfall()
