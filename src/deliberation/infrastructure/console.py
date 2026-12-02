"""Console sink: prints each Round of the Deliberation as it happens."""

import sys
from typing import TextIO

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
)


class ConsoleSink:
    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream = stream or sys.stdout
        self._round = 0

    def _print(self, line: str = "") -> None:
        print(line, file=self._stream, flush=True)

    def emit(self, event: Event) -> None:
        match event:
            case DeliberationStarted():
                models = ", ".join(f"{role}={model}" for role, model in event.models.items())
                self._print(f"Deliberation started (Round Ceiling {event.round_ceiling})")
                self._print(f"  Request: {event.request}")
                self._print(f"  Models: {models}")
            case TurnCompleted():
                if event.round != self._round:
                    self._round = event.round
                    self._print()
                    self._print(f"=== Round {event.round} ===")
                self._print(f"{event.role.capitalize()}: {event.message}")
                if event.actions:
                    self._print(f"    {', '.join(event.actions)}")
                self._print(f"    Confidence {event.confidence:.2f} ({event.confidence_reason})")
            case RuleViolationEvent():
                item = f" [{event.item_id}]" if event.item_id else ""
                self._print(f"  ! Rule violation{item} {event.kind}: {event.detail}")
            case SignalRejected():
                self._print(f"  ! Satisfaction Signal rejected: {'; '.join(event.reasons)}")
            case RoundScored():
                delta = "" if event.delta is None else f" ({event.delta:+d})"
                self._print(f"  Disagreement Score {event.score}{delta}")
                for gap in event.confidence_gaps:
                    self._print(f"  ! Confidence gap: {gap}")
            case Terminated():
                self._print()
                self._print(f"=== Terminated: {event.reason} (Round {event.round}) ===")
                self._print(f"  {event.explanation}")
            case DecisionReady():
                self._print("Decision Document ready.")
            case RunFailed():
                self._print(f"Run failed: {event.error}")
