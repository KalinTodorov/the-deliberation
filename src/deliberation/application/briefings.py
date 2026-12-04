"""Briefings: the factual, per-Round context each agent sees. Static personas
live in the prompt repository; only facts go here (SPEC).

A rendered turn is used twice: as the other agent's latest turn in the next
briefing, and as one entry of the transcript the Summarizer reads.
"""

from collections.abc import Sequence

from deliberation.domain.ledger import Challenge, DroppedChallenge, Ledger, ProposalItem
from deliberation.domain.termination import Termination, TerminationConfig
from deliberation.domain.turns import Confidence, CriticTurn, ProposerTurn


def render_ledger(ledger: Ledger) -> str:
    lines = ["Ledger:"]
    for item in ledger.items.values():
        lines.append(f"  {item.id} [{item.kind}, {item.status}] {item.text}")
    for c in ledger.challenges.values():
        target = c.target or f"gap: {c.gap}"
        lines.append(f"  {c.id} [{c.severity}, {c.status}] -> {target}: {c.challenge}")
    return "\n".join(lines)


def _footer(message: str, confidence: Confidence) -> list[str]:
    return [
        f"  Message: {message}",
        f"  Confidence: {confidence.score:.2f} ({confidence.reason})",
    ]


def render_proposer_turn(
    round_number: int, turn: ProposerTurn, new_items: Sequence[ProposalItem]
) -> str:
    lines = [f"Round {round_number} Proposer:"]
    for r in turn.responses:
        lines.append(f"  {r.action} {r.challenge_id}: {r.argument}")
        if r.replacement:
            lines.append(f"    New wording: {r.replacement}")
    for item in new_items:
        link = f" (answers {item.answers_challenge})" if item.answers_challenge else ""
        lines.append(f"  new {item.id} [{item.kind}]{link}: {item.text}")
    lines += _footer(turn.message, turn.confidence)
    return "\n".join(lines)


def render_critic_turn(
    round_number: int,
    turn: CriticTurn,
    admitted: Sequence[Challenge],
    dropped: Sequence[DroppedChallenge],
) -> str:
    lines = [f"Round {round_number} Critic:"]
    for v in turn.verdicts:
        role = f" (deciding role: {v.deciding_role})" if v.deciding_role else ""
        lines.append(f"  {v.action} {v.challenge_id}{role}: {v.note}")
    for c in admitted:
        target = c.target or f"gap: {c.gap}"
        lines.append(f"  new {c.id} [{c.severity}] -> {target}: {c.challenge}")
        lines.append(f"    Scenario: {c.scenario}")
        lines.append(f"    Would resolve it: {c.resolution_hint}")
    for d in dropped:
        lines.append(f"  dropped {d.id}: {d.reason}")
    lines.append(f"  Satisfaction Signal: {'given' if turn.satisfied else 'not given'}")
    lines += _footer(turn.message, turn.confidence)
    return "\n".join(lines)


def proposer_briefing(
    system_context: str, request: str, ledger: Ledger, last_critic_turn: str | None
) -> str:
    parts = [
        f"System Context:\n{system_context}",
        f"Feature Request:\n{request}",
        render_ledger(ledger),
    ]
    open_ids = [c.id for c in ledger.open_challenges()]
    parts.append("Open Challenges: " + (", ".join(open_ids) or "none"))
    if last_critic_turn:
        parts.append(f"Critic's latest turn:\n{last_critic_turn}")
    return "\n\n".join(parts)


def critic_briefing(
    system_context: str,
    request: str,
    ledger: Ledger,
    last_proposer_turn: str,
    config: TerminationConfig,
    per_round_limit: int,
) -> str:
    # The signal is judged after this turn's verdicts and new Challenges, so the
    # only fact known now is whether the Round is early enough to forbid it.
    open_ids = ", ".join(c.id for c in ledger.open_challenges()) or "none"
    signal = (
        "possible this Round (valid only if you raise no new Challenge)"
        if ledger.round >= config.min_round
        else f"not allowed before Round {config.min_round}"
    )
    rules = (
        f"Round {ledger.round} rules: at most {per_round_limit} new Challenges; "
        f"Satisfaction Signal {signal}; "
        f"Open Challenges needing verdicts: {open_ids}."
    )
    return "\n\n".join(
        [
            f"System Context:\n{system_context}",
            f"Feature Request:\n{request}",
            render_ledger(ledger),
            rules,
            f"Proposer's latest turn:\n{last_proposer_turn}",
        ]
    )


def summarizer_briefing(transcript: Sequence[str], ledger: Ledger, termination: Termination) -> str:
    return "\n\n".join(
        [
            f"Termination Reason: {termination.reason} — {termination.explanation}",
            render_ledger(ledger),
            "Transcript:\n" + "\n\n".join(transcript),
        ]
    )


def grader_briefing(
    request: str,
    document: str,
    hidden_ambiguities: Sequence[str],
    target_question: str,
    owner: str | None = None,
    pitfalls: Sequence[str] = (),
) -> str:
    """The Feature Request, the rendered Decision Document and the yardstick.
    Never the transcript: what is graded is what reaches the reader."""

    def numbered(texts: Sequence[str]) -> str:
        return "\n".join(f"{n}. {text}" for n, text in enumerate(texts, start=1))

    parts = [
        f"Feature Request:\n{request}",
        f"Decision Document:\n{document}",
        f"Hidden Ambiguities:\n{numbered(hidden_ambiguities)}",
        f"Target Question:\n{target_question}",
    ]
    if owner is not None:
        parts.append(f"Expected Owner of the Target Question:\n{owner}")
    parts.append(f"Pitfalls:\n{numbered(pitfalls)}" if pitfalls else "Pitfalls:\nnone listed")
    return "\n\n".join(parts)
