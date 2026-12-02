"""Writes an Eval report into its own timestamped folder under ``evals/``:
``report.md`` for people and ``report.json`` for scripts that compare Evals.
Every line comes from the validated report; the writer adds layout only."""

from datetime import datetime
from pathlib import Path

from deliberation.domain.evaluation import EvalReport, Headline, RequestResult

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
    reached``. Grading failures are named apart, never counted as missed."""
    h = headline
    line = (
        f"{h.completed}/{h.runs} runs completed · "
        f"{h.surfaced}/{h.ambiguities} Hidden Ambiguities surfaced "
        f"({h.partly} partly, {h.missed} missed) · "
        f"{h.reached}/{h.target_questions} Target Questions reached"
    )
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
    return f"{result.name} ({result.run_id}): {outcome}"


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
        "",
    ]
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
    return lines


def render_report_markdown(report: EvalReport) -> str:
    lines = [
        "# Eval report",
        "",
        f"**{headline_text(report.headline)}**",
        "",
        f"- Created: {report.created}",
        f"- Grader: {report.grader_model}",
        "",
    ]
    for result in report.results:
        lines += _request(result)
    return "\n".join(lines)


def write_report(folder: Path, report: EvalReport) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / REPORT_JSON).write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    (folder / REPORT_MARKDOWN).write_text(render_report_markdown(report), encoding="utf-8")
