"""Disagreement Score and Confidence gaps, computed from the Ledger (SPEC).

Disagreement is measured, not narrated: 2 per open Blocking Challenge plus 1
per open Minor Challenge, with the change from the previous Round.
"""

from dataclasses import dataclass


def disagreement_score(open_blocking: int, open_minor: int) -> int:
    return 2 * open_blocking + open_minor


@dataclass(frozen=True)
class RoundScore:
    round: int
    score: int
    delta: int | None
    proposer_confidence: float
    critic_confidence: float
    confidence_gaps: tuple[str, ...]


def confidence_gaps(
    proposer_confidence: float, critic_confidence: float, open_blocking: int
) -> tuple[str, ...]:
    gaps: list[str] = []
    if critic_confidence >= 0.75 and open_blocking >= 1:
        gaps.append(
            f"Critic Confidence {critic_confidence:.2f} contradicts {open_blocking} open "
            "Blocking Challenge(s)."
        )
    if proposer_confidence >= 0.75 and open_blocking >= 2:
        gaps.append(
            f"Proposer Confidence {proposer_confidence:.2f} contradicts {open_blocking} open "
            "Blocking Challenges."
        )
    return tuple(gaps)
