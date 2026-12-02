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


def score_round(
    round_number: int,
    *,
    open_blocking: int,
    open_minor: int,
    proposer_confidence: float,
    critic_confidence: float,
    previous: RoundScore | None,
) -> RoundScore:
    """Score a Round from the Ledger's open Challenges and both Confidences;
    the change is measured from the previous Round (none in Round 1)."""
    score = disagreement_score(open_blocking, open_minor)
    return RoundScore(
        round=round_number,
        score=score,
        delta=None if previous is None else score - previous.score,
        proposer_confidence=proposer_confidence,
        critic_confidence=critic_confidence,
        confidence_gaps=confidence_gaps(proposer_confidence, critic_confidence, open_blocking),
    )
