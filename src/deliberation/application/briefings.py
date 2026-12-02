"""Briefings: the factual, per-Round context each agent sees. Static personas
live in the prompt repository; only facts go here (SPEC).
"""

from deliberation.domain.ledger import Ledger
from deliberation.domain.termination import Termination, TerminationConfig


def render_ledger(ledger: Ledger) -> str:
    lines = ["Ledger:"]
    for item in ledger.items.values():
        lines.append(f"  {item.id} [{item.kind}, {item.status}] {item.text}")
    for c in ledger.challenges.values():
        target = c.target or f"gap: {c.gap}"
        lines.append(f"  {c.id} [{c.severity}, {c.status}] -> {target}: {c.challenge}")
    return "\n".join(lines)


def proposer_briefing(
    system_context: str, request: str, ledger: Ledger, last_critic_message: str | None
) -> str:
    parts = [
        f"System Context:\n{system_context}",
        f"Feature Request:\n{request}",
        render_ledger(ledger),
    ]
    open_ids = [c.id for c in ledger.open_challenges()]
    parts.append(
        "Open Challenges to answer (defend / revise / concede): " + (", ".join(open_ids) or "none")
    )
    if last_critic_message:
        parts.append(f"Critic's latest message:\n{last_critic_message}")
    return "\n\n".join(parts)


def critic_briefing(
    system_context: str,
    request: str,
    ledger: Ledger,
    last_proposer_message: str | None,
    config: TerminationConfig,
    per_round_limit: int,
) -> str:
    signal_allowed = ledger.round >= config.min_round and not ledger.open_blocking()
    open_ids = ", ".join(c.id for c in ledger.open_challenges()) or "none"
    signal = "allowed" if signal_allowed else "not allowed yet"
    rules = (
        f"Round {ledger.round} rules: at most {per_round_limit} new Challenges; "
        f"Satisfaction Signal {signal}; "
        f"give a verdict on each open Challenge: {open_ids}."
    )
    parts = [
        f"System Context:\n{system_context}",
        f"Feature Request:\n{request}",
        render_ledger(ledger),
        rules,
    ]
    if last_proposer_message:
        parts.append(f"Proposer's latest message:\n{last_proposer_message}")
    return "\n\n".join(parts)


def summarizer_briefing(transcript: str, ledger: Ledger, termination: Termination) -> str:
    return "\n\n".join(
        [
            f"Termination Reason: {termination.reason} — {termination.explanation}",
            render_ledger(ledger),
            f"Transcript:\n{transcript}",
        ]
    )
