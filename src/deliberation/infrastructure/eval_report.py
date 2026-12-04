"""Writes an Eval report into its own timestamped folder under ``evals/``:
``report.md`` for people and ``report.json`` for scripts that compare Evals.
Every line comes from the validated report; the writer adds layout only."""

from datetime import datetime
from pathlib import Path

from deliberation.domain.evaluation import DebateStats, EvalReport, Headline, RequestResult

REPORT_JSON = "report.json"
REPORT_MARKDOWN = "report.md"
# How a request that was not graded is named, in the terminal and the report.
FAILED = {"run_failed": "Run failed", "grading_failed": "Grading failed"}


def new_eval_folder(evals_dir: Path, now: datetime) -> Path:
    """``<evals_dir>/<date>-<time>``, e.g. ``evals/20261202-143012``."""
    return evals_dir / f"{now:%Y%m%d-%H%M%S}"


def headline_text(headline: Headline) -> str:
    """One line on how an Eval went, e.g. ``20/21 runs completed · 41/50
    Hidden Ambiguities surfaced (5 partly, 4 missed) · 16/20 Target Questions
    reached``, then the Pitfalls fallen into and the decisions given to the
    right owner when the requests list them. Grading failures are named
    apart, never counted as missed."""
    h = headline
    line = (
        f"{h.completed}/{h.runs} runs completed · "
        f"{h.surfaced}/{h.ambiguities} Hidden Ambiguities surfaced "
        f"({h.partly} partly, {h.missed} missed) · "
        f"{h.reached}/{h.target_questions} Target Questions reached"
    )
    if h.pitfalls:
        line += f" · {h.fell_in}/{h.pitfalls} Pitfalls fallen into"
    if h.owners:
        line += f" · {h.owned}/{h.owners} decisions owned"
    if h.grading_failures:
        line += f" · {h.grading_failures} grading failed"
    return line


def result_line(result: RequestResult) -> str:
    """One line on how one request went, as the terminal shows it, e.g.
    ``goes-cold (<run ID>): 4/5 surfaced (1 partly, 0 missed) · Target
    Question reached``."""
    if result.status in FAILED:
        outcome = f"{FAILED[result.status].lower()}: {result.error}"
    else:
        kinds = [a.verdict for a in result.ambiguities]
        target = result.target_verdict
        reached = target is not None and target.verdict == "reached"
        outcome = (
            f"{kinds.count('surfaced')}/{len(kinds)} surfaced "
            f"({kinds.count('partly')} partly, {kinds.count('missed')} missed) · "
            f"Target Question {'reached' if reached else 'not reached'}"
        )
        fell = [p for p in result.pitfalls if p.verdict == "fell_in"]
        if result.pitfalls:
            outcome += f" · {len(fell)}/{len(result.pitfalls)} Pitfalls"
        if result.owner_verdict is not None:
            outcome += f" · owner {result.owner_verdict.verdict.replace('_', ' ')}"
    return f"{result.name} ({result.run_id}): {outcome}"


def debate_text(debate: DebateStats) -> str:
    """One line on how a debate went, counted from its events, e.g. ``8
    Challenges (3 blocking): 6 resolved, 2 escalated · Proposer 4 revised, 3
    defended, 0 conceded · 1 rule violation``."""
    d = debate
    closed = ", ".join(
        f"{n} {name}"
        for name, n in (
            ("resolved", d.resolved),
            ("escalated", d.escalated),
            ("contested", d.contested),
            ("open", d.open),
        )
        if n
    )
    violations = f"{d.rule_violations} rule violation{'s' if d.rule_violations != 1 else ''}"
    if d.violation_kinds:
        violations += " (" + ", ".join(f"{k} {n}" for k, n in d.violation_kinds.items()) + ")"
    line = (
        f"{d.challenges} Challenges ({d.blocking} blocking): {closed or 'none closed'} · "
        f"Proposer {d.revised} revised, {d.defended} defended, {d.conceded} conceded · "
        f"Critic {d.maintained} maintained · {violations}"
    )
    if d.signals_rejected:
        line += f" · {d.signals_rejected} Satisfaction Signals rejected"
    return line


def _cell(text: str) -> str:
    """Text safe inside a Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|") or "—"


def _request(result: RequestResult) -> list[str]:
    rounds = f"{result.rounds} Round{'s' if result.rounds != 1 else ''}"
    reason = result.termination_reason or "no Termination Reason"
    models = ", ".join(f"{role}={model}" for role, model in result.models.items())
    stats, grading = result.run_stats, result.grading_usage
    lines = [
        f"## {result.title} (`{result.name}`)",
        "",
        f"- Run: `{result.run_id}` · {reason} · {rounds}",
        f"- Models: {models or 'not recorded'}",
        f"- Debate: {stats.prompt_tokens} prompt + {stats.completion_tokens} completion tokens, "
        f"${stats.cost:.4f}",
        f"- Grading: {grading.prompt_tokens} prompt + {grading.completion_tokens} completion "
        f"tokens, ${grading.cost:.4f}",
    ]
    if result.debate is not None:
        lines.append(f"- Debate quality: {debate_text(result.debate)}")
    lines.append("")
    if result.status != "graded":
        label = FAILED[result.status]
        return [*lines, f"**{label}:** {result.error or 'no error recorded'}", ""]
    lines += [
        "| # | Hidden Ambiguity | Verdict | Evidence | Reason |",
        "| --- | --- | --- | --- | --- |",
    ]
    for n, a in enumerate(result.ambiguities, start=1):
        verdict = a.verdict if a.verdict == "surfaced" else f"**{a.verdict}**"
        lines.append(
            f"| {n} | {_cell(a.ambiguity)} | {verdict} | {_cell(a.evidence)} | {_cell(a.reason)} |"
        )
    lines.append("")
    target = result.target_verdict
    if target is not None:
        shown = "reached" if target.verdict == "reached" else "not reached"
        lines += [
            f"**Target Question:** {result.target_question} — **{shown}**",
            "",
            f"- Evidence: {_cell(target.evidence)}",
            f"- Reason: {_cell(target.reason)}",
            "",
        ]
    owner = result.owner_verdict
    if owner is not None:
        lines += [
            f"**Owner:** {result.owner} — **{owner.verdict.replace('_', ' ')}**",
            "",
            f"- Evidence: {_cell(owner.evidence)}",
            f"- Reason: {_cell(owner.reason)}",
            "",
        ]
    if result.pitfalls:
        lines += [
            "| # | Pitfall | Verdict | Evidence | Reason |",
            "| --- | --- | --- | --- | --- |",
        ]
        for n, p in enumerate(result.pitfalls, start=1):
            verdict = "avoided" if p.verdict == "avoided" else "**fell in**"
            lines.append(
                f"| {n} | {_cell(p.pitfall)} | {verdict} | {_cell(p.evidence)} | "
                f"{_cell(p.reason)} |"
            )
        lines.append("")
    return lines


def render_report_markdown(report: EvalReport) -> str:
    lines = [
        "# Eval report",
        "",
        f"**{headline_text(report.headline)}**",
        "",
        f"- Created: {report.created}",
        f"- Grader: {report.grader_model}",
    ]
    if report.headline.debate.challenges:
        lines.append(f"- Debate quality, all runs: {debate_text(report.headline.debate)}")
    lines.append("")
    for result in report.results:
        lines += _request(result)
    return "\n".join(lines)


def write_report(folder: Path, report: EvalReport) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / REPORT_JSON).write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    (folder / REPORT_MARKDOWN).write_text(render_report_markdown(report), encoding="utf-8")
