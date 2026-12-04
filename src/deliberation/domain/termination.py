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
    round_number: int,
    open_blocking_ids: Sequence[str],
    config: TerminationConfig,
    raised_ids: Sequence[str] = (),
) -> SignalRejection | None:
    """Return the reasons a Satisfaction Signal is invalid, or None if valid.

    `raised_ids` are the Challenges admitted in the signalling turn. A Critic
    that is still asking is not satisfied: every Challenge gets at least one
    Proposer answer before the Deliberation can end on a signal, so how long a
    debate runs follows how many fronts the request opens, not the floor."""
    reasons: list[str] = []
    if round_number < config.min_round:
        reasons.append(f"Round {round_number} is before the minimum Round {config.min_round}")
    if open_blocking_ids:
        reasons.append("Blocking Challenges still open: " + ", ".join(open_blocking_ids))
    if raised_ids:
        reasons.append(
            "New Challenges raised in the same turn still need the Proposer's answer: "
            + ", ".join(raised_ids)
        )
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
    open_challenge_ids: Sequence[str],
    config: TerminationConfig,
) -> Termination | None:
    """Check the three endings in order; None means the Deliberation continues.
    The explanation names the Challenges still open, which a satisfied ending
    escalates (only Minor ones can be open then) and any other ending contests."""
    if signal_valid:
        return Termination(
            "satisfied",
            f"The Critic signalled satisfaction in Round {round_number} with no Blocking "
            f"Challenge open; {_left_open(open_challenge_ids, 'Minor', 'escalated to humans')}",
        )
    contested = "recorded as Contested Open Questions"
    if quiet_streak >= config.quiet_rounds:
        return Termination(
            "stalemate",
            f"{quiet_streak} consecutive Rounds made no substantive Ledger change; "
            f"{_left_open(open_challenge_ids, 'open', contested)}",
        )
    if round_number >= config.round_ceiling:
        return Termination(
            "ceiling",
            f"The Round Ceiling of {config.round_ceiling} was reached; "
            f"{_left_open(open_challenge_ids, 'open', contested)}",
        )
    return None


def _left_open(ids: Sequence[str], kind: str, fate: str) -> str:
    if not ids:
        return "there was no Challenge left open."
    if len(ids) == 1:
        return f"the {kind} Challenge {ids[0]} is {fate}."
    return f"the {kind} Challenges {', '.join(ids)} are {fate}."
