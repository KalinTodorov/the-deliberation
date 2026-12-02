"""Termination policy: satisfied, then stalemate, then the Round Ceiling.

The Satisfaction Signal is verified against the Ledger, not taken on trust.
The Round Ceiling is only a backstop (SPEC, ADR 0001).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

TerminationReason = Literal["satisfied", "stalemate", "ceiling"]


@dataclass(frozen=True)
class TerminationConfig:
    min_round: int = 2
    quiet_rounds: int = 2
    round_ceiling: int = 6

    def __post_init__(self) -> None:
        if self.min_round < 1 or self.quiet_rounds < 1:
            raise ValueError("the minimum Round and the quiet Rounds must be at least 1")
        if self.round_ceiling < self.min_round:
            raise ValueError(
                f"Round Ceiling {self.round_ceiling} is before the minimum Round "
                f"{self.min_round}, so no Satisfaction Signal could ever be valid"
            )


@dataclass(frozen=True)
class SignalRejection:
    reasons: tuple[str, ...]


def validate_signal(
    round_number: int, open_blocking_ids: Sequence[str], config: TerminationConfig
) -> SignalRejection | None:
    """Return the reasons a Satisfaction Signal is invalid, or None if valid."""
    reasons: list[str] = []
    if round_number < config.min_round:
        reasons.append(f"Round {round_number} is before the minimum Round {config.min_round}")
    if open_blocking_ids:
        reasons.append("Blocking Challenges still open: " + ", ".join(open_blocking_ids))
    return SignalRejection(tuple(reasons)) if reasons else None


@dataclass(frozen=True)
class Termination:
    reason: TerminationReason
    explanation: str


def decide_termination(
    *,
    round_number: int,
    signal_valid: bool,
    quiet_streak: int,
    config: TerminationConfig,
) -> Termination | None:
    """Check the three endings in order; None means the Deliberation continues."""
    if signal_valid:
        return Termination(
            "satisfied",
            f"The Critic signalled satisfaction in Round {round_number} with no Blocking "
            "Challenge open; remaining Minor Challenges were escalated to humans.",
        )
    if quiet_streak >= config.quiet_rounds:
        return Termination(
            "stalemate",
            f"{quiet_streak} consecutive Rounds made no substantive Ledger change; "
            "open Challenges are recorded as Contested Open Questions.",
        )
    if round_number >= config.round_ceiling:
        return Termination(
            "ceiling",
            f"The Round Ceiling of {config.round_ceiling} was reached; open Challenges "
            "are recorded as Contested Open Questions.",
        )
    return None
