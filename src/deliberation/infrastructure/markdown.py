"""Renders a Decision Document as Markdown. Every line comes from the
validated document; the renderer adds layout and fixed wording only.

The order follows the reader: what was decided, what a human must still
decide, the agreed scope in detail, how the disagreements ended, and last the
engine's own record of the Deliberation."""

from deliberation.domain.decision import (
    DecisionDocument,
    OpenQuestion,
    ScopeEntry,
    TensionEntry,
)

FATE_LABELS = {
    "accepted": "Accepted",
    "upheld": "Upheld after challenge",
    "revised": "Revised after challenge",
    "escalated": "Escalated to a decision owner",
    "contested": "Contested, unresolved",
    "withdrawn": "Withdrawn",
}

ROLE_LABELS = {"proposer": "Proposer", "critic": "Critic", "summarizer": "Summarizer"}


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def outcome_line(doc: DecisionDocument) -> str:
    """The document's status in one phrase, for its header."""
    pending = len(doc.open_questions)
    if doc.termination_reason == "satisfied":
        if not pending:
            return "Agreed: no decision left open"
        return f"Agreed: {_plural(pending, 'decision')} for a named owner"
    if doc.termination_reason == "stalemate":
        return f"Not agreed: stalemate, {_plural(pending, 'decision')} contested"
    return f"Not agreed: stopped at the Round Ceiling, {_plural(pending, 'decision')} open"


def _history(entry: ScopeEntry) -> str:
    p = entry.provenance
    history = [f"Round {p.proposed_round}"]
    if p.answers_challenge:
        history.append(f"answers {p.answers_challenge}")
    history += [f"challenged by {c.id}" for c in p.challenged_by]
    history += [f"revised in Round {r.round}" for r in p.revisions]
    return "; ".join(history)


def _scope(entries: list[ScopeEntry], empty: str) -> list[str]:
    if not entries:
        return [f"_{empty}_"]
    return [f"- **{e.id}** {e.text}  \n  _{_history(e)}_" for e in entries]


def _question(number: int, q: OpenQuestion) -> list[str]:
    kind = "Contested" if q.contested else q.severity.capitalize()
    lines = [
        f"### 2.{number} {q.challenge_id} · {kind}",
        "",
        f"**Decision needed.** {q.question}",
        "",
        f"**Owner.** {q.deciding_role[0].upper()}{q.deciding_role[1:]}",
        "",
        f"**Why it matters.** {q.why_it_matters}",
    ]
    if q.contested:
        lines += [
            "",
            f"**Proposer's position.** {q.proposer_position or 'None recorded.'}",
            "",
            f"**Critic's position.** {q.critic_position or 'None recorded.'}",
        ]
    return [*lines, ""]


def _tension(t: TensionEntry) -> list[str]:
    if not t.challenge_id:  # a document from before tensions were structured
        return [f"- {t.critic}", ""]
    against = f" against {t.target}" if t.target else ""
    return [
        f"### {t.challenge_id}{against}",
        "",
        f"> **Critic:** {t.critic}",
        ">",
        f"> **Proposer:** {t.proposer}",
        "",
        f"**Outcome.** {t.outcome}.",
        "",
    ]


def _confidence(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def render_decision_markdown(doc: DecisionDocument) -> str:
    counts = (
        f"{len(doc.scope_in)} in · {len(doc.scope_out)} out · "
        f"{_plural(len(doc.assumptions), 'assumption')} · "
        f"{len(doc.success_criteria)} success criteria"
    )
    lines = [
        f"# {doc.title or 'Decision Record'}",
        "",
        "| Decision Record | |",
        "| --- | --- |",
        f"| **Feature request** | {_cell(doc.request)} |",
        f"| **Outcome** | {outcome_line(doc)} |",
        f"| **Deliberation** | {_plural(doc.rounds, 'Round')} between Proposer and Critic |",
        f"| **Scope** | {counts} |",
        "",
        "## 1. Executive summary",
        "",
        doc.summary,
        "",
    ]
    if doc.key_decisions:
        lines += [
            "**Key decisions**",
            "",
            *[f"{n}. {d}" for n, d in enumerate(doc.key_decisions, 1)],
            "",
        ]

    lines += ["## 2. Decisions required", ""]
    if not doc.open_questions:
        lines += ["_None: the Deliberation settled every point it raised._", ""]
    for n, q in enumerate(doc.open_questions, 1):
        lines += _question(n, q)

    lines += [
        "## 3. Agreed scope",
        "",
        "### 3.1 In scope",
        "",
        *_scope(doc.scope_in, "Nothing in scope."),
        "",
        "### 3.2 Out of scope",
        "",
        *_scope(doc.scope_out, "Nothing explicitly excluded."),
        "",
        "## 4. Assumptions",
        "",
    ]
    if doc.assumptions:
        lines += ["| ID | Assumption | Status |", "| --- | --- | --- |"]
        lines += [
            f"| **{a.id}** | {_cell(a.text)} | {FATE_LABELS.get(a.fate, a.fate)} |"
            for a in doc.assumptions
        ]
    else:
        lines.append("_None stated._")
    lines += ["", "## 5. Success criteria", ""]
    lines += [f"- **{c.id}** {c.text}" for c in doc.success_criteria] or ["_None stated._"]
    lines += ["", "## 6. Rejected during the Deliberation", ""]
    lines += [f"- **{r.id}** {r.text}  \n  _{r.reason}_" for r in doc.rejected] or [
        "_Nothing was withdrawn._"
    ]

    lines += ["", "## 7. Key tensions and how they ended", ""]
    if not doc.key_tensions:
        lines += ["_None recorded._", ""]
    for t in doc.key_tensions:
        lines += _tension(t)

    lines += ["## 8. Notes for the delivery team", ""]
    lines += [f"- {note}" for note in doc.delivery_notes] or ["_None._"]

    lines += [
        "",
        "---",
        "",
        "## Appendix A. Deliberation record",
        "",
        f"**Ending.** {doc.termination_reason.capitalize()}: {doc.termination_explanation}",
        "",
        "The Disagreement Score counts what is still open after each Round "
        "(2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own "
        "rating of the scope as it stands.",
        "",
        "| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |",
        "| --- | --- | --- | --- | --- |",
        *[
            f"| {t.round} | {t.score} | {'-' if t.delta is None else f'{t.delta:+d}'} "
            f"| {_confidence(t.proposer_confidence)} | {_confidence(t.critic_confidence)} |"
            for t in doc.trajectory
        ],
        "",
        "**Confidence gaps.** "
        + ("; ".join(doc.confidence_gaps) if doc.confidence_gaps else "None."),
        "",
        "## Appendix B. Run details",
        "",
    ]
    lines += [f"- {ROLE_LABELS.get(r, r)}: `{m}`" for r, m in doc.models.items()]
    lines += [
        f"- Tokens: {doc.run_stats.prompt_tokens:,} prompt, "
        f"{doc.run_stats.completion_tokens:,} completion",
        f"- Cost: ${doc.run_stats.cost:.4f}",
        f"- Duration: {doc.run_stats.duration_ms / 1000:.1f} s",
        "",
    ]
    return "\n".join(lines)
