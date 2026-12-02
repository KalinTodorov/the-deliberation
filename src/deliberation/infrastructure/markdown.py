"""Renders a Decision Document as Markdown. Every line comes from the
validated document; the renderer adds layout only."""

from deliberation.domain.decision import DecisionDocument, ScopeEntry


def _bullets(lines: list[str]) -> list[str]:
    return [f"- {line}" for line in lines] or ["_None._"]


def _scope(entry: ScopeEntry) -> str:
    p = entry.provenance
    history = [f"proposed in Round {p.proposed_round}"]
    if p.answers_challenge:
        history.append(f"answers {p.answers_challenge}")
    history += [f"challenged by {c.id} in Round {c.round}" for c in p.challenged_by]
    history += [f"revised in Round {r.round}" for r in p.revisions]
    return f"**{entry.id}** {entry.text} _({'; '.join(history)})_"


def render_decision_markdown(doc: DecisionDocument) -> str:
    lines = [
        "# Decision Document",
        "",
        f"**Feature Request:** {doc.request}",
        "",
        f"- Termination Reason: {doc.termination_reason} — {doc.termination_explanation}",
        f"- Rounds: {doc.rounds}",
        "",
        "## Summary",
        "",
        doc.summary,
        "",
        "## Scope",
        "",
        "### In scope",
        "",
        *_bullets([_scope(e) for e in doc.scope_in]),
        "",
        "### Out of scope",
        "",
        *_bullets([_scope(e) for e in doc.scope_out]),
        "",
        "## Assumptions",
        "",
        *_bullets([f"**{a.id}** {a.text} ({a.fate})" for a in doc.assumptions]),
        "",
        "## Success Criteria",
        "",
        *_bullets([f"**{c.id}** {c.text}" for c in doc.success_criteria]),
        "",
        "## Rejected",
        "",
        *_bullets([f"**{r.id}** {r.text} — {r.reason}" for r in doc.rejected]),
        "",
        "## Open Questions",
        "",
    ]
    if not doc.open_questions:
        lines.append("_None._")
    for q in doc.open_questions:
        marker = ", contested" if q.contested else ""
        lines.append(f"- **{q.challenge_id}** ({q.severity}{marker}) {q.question}")
        lines.append(f"  - Why it matters: {q.why_it_matters}")
        lines.append(f"  - Suggested deciding role: {q.deciding_role}")
        if q.contested:
            lines.append(f"  - Proposer's position: {q.proposer_position or 'none recorded'}")
            lines.append(f"  - Critic's position: {q.critic_position or 'none recorded'}")
    lines += [
        "",
        "## Key Tensions",
        "",
        *_bullets(doc.key_tensions),
        "",
        "## Trajectory",
        "",
        "| Round | Disagreement Score | Change |",
        "| --- | --- | --- |",
        *[
            f"| {t.round} | {t.score} | {'-' if t.delta is None else f'{t.delta:+d}'} |"
            for t in doc.trajectory
        ],
        "",
        "## Confidence Gaps",
        "",
        *_bullets(doc.confidence_gaps),
        "",
        "## Run Stats",
        "",
        f"- Tokens: {doc.run_stats.prompt_tokens} prompt, "
        f"{doc.run_stats.completion_tokens} completion",
        f"- Cost: ${doc.run_stats.cost:.4f}",
        f"- Duration: {doc.run_stats.duration_ms / 1000:.1f} s",
        "",
    ]
    return "\n".join(lines)
